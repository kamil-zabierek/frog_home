"""Strumień SSE ze zmianami danych (patrz app/live.py)."""

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse

from ..database import SessionLocal
from ..live import broadcaster, event_stream
from ..security import current_user

router = APIRouter(prefix="/api/live", tags=["live"])


def _check_login(request: Request) -> None:
    # Krótka, własna sesja bazy zamiast zależności (patrz security.SELF_AUTH_PATHS).
    with SessionLocal() as db:
        current_user(request, db)


@router.get("")
async def live(request: Request):
    await run_in_threadpool(_check_login, request)
    return StreamingResponse(
        event_stream(request, broadcaster.subscribe()),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
