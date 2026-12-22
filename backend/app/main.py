from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles

from . import migrate
from .constants import ICONS_DIR
from .database import SessionLocal
from .live import close_streams_on_shutdown, publish_changes
from .routers import ROUTERS
from .security import require_login
from .seed import seed


def _prepare_database() -> None:
    migrate.upgrade()
    with SessionLocal() as db:
        seed(db)


@asynccontextmanager
async def lifespan(_: FastAPI):
    await run_in_threadpool(_prepare_database)
    yield


# Cała aplikacja tylko dla zalogowanych (wyjątki: security.PUBLIC_PATHS).
app = FastAPI(title="Frog Home", lifespan=lifespan, dependencies=[Depends(require_login)])
for router in ROUTERS:
    app.include_router(router)
# Ikony kategorii zakupów (pliki z app/data/icons).
app.mount("/api/icons", StaticFiles(directory=ICONS_DIR), name="icons")
# Po każdej udanej zmianie danych powiadamiamy otwarte karty (SSE).
app.middleware("http")(publish_changes)
close_streams_on_shutdown()


@app.get("/api/health")
def health():
    return {"status": "ok"}
