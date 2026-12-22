"""Powiadomienia na żywo (Server-Sent Events).

Każda udana zmiana danych (POST/PUT/PATCH/DELETE pod /api/) jest rozgłaszana do
wszystkich otwartych kart jako zdarzenie „change”, a frontend od razu pobiera
świeże dane. Treść zmian nie idzie przez SSE: klient i tak ma swoje GET-y.

Rozgłaszanie działa w obrębie jednego procesu: uvicorn uruchamiamy bez --workers.
"""

import asyncio
import functools
from collections.abc import AsyncIterator

from fastapi import Request

HEARTBEAT_SECONDS = 25
# Zmiany, które nie dotyczą danych widzianych przez innych.
SILENT_PATHS = frozenset({"/api/auth/login", "/api/auth/logout", "/api/auth/password"})
MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
# Numer wersji danych nadany przez tę zmianę — karta, która ją zrobiła, pomija własne zdarzenie SSE.
VERSION_HEADER = "X-Live-Version"


class Broadcaster:
    def __init__(self) -> None:
        self._queues: set[asyncio.Queue[int | None]] = set()
        self.version = 0

    def subscribe(self) -> asyncio.Queue[int | None]:
        queue: asyncio.Queue[int | None] = asyncio.Queue(maxsize=1)
        self._queues.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        self._queues.discard(queue)

    @property
    def subscribers(self) -> int:
        return len(self._queues)

    @staticmethod
    def _offer(queue: asyncio.Queue, item: int | None) -> None:
        # Kolejka trzyma najwyżej jedno zdarzenie: kilka zmian naraz = jedno odświeżenie.
        if queue.full():
            queue.get_nowait()
        queue.put_nowait(item)

    def publish(self) -> None:
        self.version += 1
        for queue in list(self._queues):
            self._offer(queue, self.version)

    def close_all(self) -> None:
        """Kończy otwarte strumienie."""
        for queue in list(self._queues):
            self._offer(queue, None)


broadcaster = Broadcaster()


def close_streams_on_shutdown() -> None:
    """Kończy strumienie SSE na samym początku wyłączania uvicorna.

    Uvicorn przy wyłączaniu najpierw czeka, aż wszystkie połączenia się zamkną, a dopiero
    potem odpala lifespan — otwarte karty blokowałyby restart do --timeout-graceful-shutdown,
    po którym uvicorn przerywa je z błędem w logach. Uvicorn nie ma na to publicznego
    punktu zaczepienia, więc owijamy Server.shutdown (bezpiecznie przy wielokrotnym wywołaniu).
    """
    from uvicorn.server import Server

    original = Server.shutdown
    if getattr(original, "closes_live_streams", False):
        return

    @functools.wraps(original)
    async def shutdown(self, *args, **kwargs):
        broadcaster.close_all()
        await original(self, *args, **kwargs)

    shutdown.closes_live_streams = True
    Server.shutdown = shutdown


def should_publish(method: str, path: str, status_code: int) -> bool:
    return method in MUTATING_METHODS and path.startswith("/api/") and path not in SILENT_PATHS and status_code < 400


async def publish_changes(request: Request, call_next):
    """Middleware HTTP: po udanej zmianie danych powiadamia wszystkie karty."""
    response = await call_next(request)
    if should_publish(request.method, request.url.path, response.status_code):
        broadcaster.publish()
        response.headers[VERSION_HEADER] = str(broadcaster.version)
    return response


async def event_stream(request: Request, queue: asyncio.Queue[int | None]) -> AsyncIterator[str]:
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
