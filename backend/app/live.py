"""Powiadomienia na żywo (Server-Sent Events).

Każda udana zmiana danych (POST/PUT/PATCH/DELETE pod /api/) jest rozgłaszana do
wszystkich otwartych kart jako zdarzenie „change”, a frontend od razu pobiera
świeże dane. Treść zmian nie idzie przez SSE: klient i tak ma swoje GET-y.

Rozgłaszanie działa w obrębie jednego procesu: uvicorn uruchamiamy bez --workers.
"""

import asyncio

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from .auth import current_user
from .database import SessionLocal

router = APIRouter(prefix="/api/live", tags=["live"])

HEARTBEAT_SECONDS = 25
# Zmiany, które nie dotyczą danych widzianych przez innych.
SILENT_PATHS = {"/api/auth/login", "/api/auth/logout", "/api/auth/password"}
MUTATING_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


class Broadcaster:
    def __init__(self) -> None:
        self._queues: set[asyncio.Queue] = set()
        self.version = 0

    def subscribe(self) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue(maxsize=1)
        self._queues.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._queues.discard(queue)

    @property
    def subscribers(self) -> int:
        return len(self._queues)

    def _offer(self, queue: asyncio.Queue, item) -> None:
        # Kolejka trzyma najwyżej jedno zdarzenie: kilka zmian naraz = jedno odświeżenie.
        if queue.full():
            queue.get_nowait()
        queue.put_nowait(item)

    def publish(self) -> None:
        self.version += 1
        for queue in list(self._queues):
            self._offer(queue, self.version)

    def close_all(self) -> None:
        """Przy zamykaniu aplikacji kończy otwarte strumienie, żeby nie blokowały wyłączenia."""
        for queue in list(self._queues):
            self._offer(queue, None)


broadcaster = Broadcaster()


def _close_streams_on_shutdown() -> None:
    """Uvicorn przy wyłączaniu najpierw czeka, aż wszystkie połączenia się zamkną, a dopiero
    potem odpala lifespan — otwarte strumienie SSE blokowałyby restart. Dlatego kończymy je
    na samym początku Server.shutdown."""
    try:
        from uvicorn.server import Server
    except ImportError:
        return
    original = Server.shutdown
    if getattr(original, "_frog_live", False):
        return

    async def shutdown(self, *args, **kwargs):
        broadcaster.close_all()
        await original(self, *args, **kwargs)

    shutdown._frog_live = True
    Server.shutdown = shutdown


_close_streams_on_shutdown()


def should_publish(method: str, path: str, status_code: int) -> bool:
    return (
        method in MUTATING_METHODS
        and path.startswith("/api/")
        and path not in SILENT_PATHS
        and status_code < 400
    )


async def publish_changes(request: Request, call_next):
    """Middleware HTTP: po udanej zmianie danych powiadamia wszystkie karty."""
    response = await call_next(request)
    if should_publish(request.method, request.url.path, response.status_code):
        broadcaster.publish()
    return response


async def _stream(request: Request, queue: asyncio.Queue):
    try:
        # retry: po zerwaniu połączenia przeglądarka łączy się ponownie po 3 s.
        yield f"retry: 3000\nevent: hello\ndata: {broadcaster.version}\n\n"
        while True:
            try:
                version = await asyncio.wait_for(queue.get(), HEARTBEAT_SECONDS)
            except TimeoutError:
                if await request.is_disconnected():
                    break
                # Zdarzenie (nie komentarz), żeby klient widział, że połączenie żyje.
                yield "event: ping\ndata: \n\n"
                continue
            if version is None:
                break
            yield f"event: change\ndata: {version}\n\n"
    finally:
        broadcaster.unsubscribe(queue)


def _check_login(request: Request) -> None:
    # Krótka, własna sesja bazy zamiast zależności (patrz auth.SELF_AUTH_PATHS).
    with SessionLocal() as db:
        current_user(request, db)


@router.get("")
async def live(request: Request):
    await run_in_threadpool(_check_login, request)
    queue = broadcaster.subscribe()
    return StreamingResponse(
        _stream(request, queue),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
