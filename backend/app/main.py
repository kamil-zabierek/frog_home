import os
from contextlib import asynccontextmanager
from datetime import date, datetime
from zoneinfo import ZoneInfo

from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, selectinload

from . import models, schemas
from .constants import (
    DEADLINE_INTERVALS,
    PERIODIC_INTERVALS,
    SHOPPING_CATEGORIES,
    interval_options,
)
from .database import Base, SessionLocal, engine, get_db
from .schedule import chore_status
from .seed import seed

TIMEZONE = ZoneInfo(os.getenv("APP_TIMEZONE", "Europe/Warsaw"))


def get_today() -> date:
    return datetime.now(TIMEZONE).date()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db, get_today())
    yield


app = FastAPI(title="Frog Home", lifespan=lifespan)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ---------- Zakupy ----------


@app.get("/api/categories")
def categories():
    return SHOPPING_CATEGORIES


@app.get("/api/shopping", response_model=list[schemas.ShoppingItemOut])
def list_shopping(db: Session = Depends(get_db)):
    return db.scalars(
        select(models.ShoppingItem).order_by(
            models.ShoppingItem.bought, models.ShoppingItem.id.desc()
        )
    ).all()


@app.post("/api/shopping", response_model=schemas.ShoppingItemOut, status_code=201)
def add_shopping(payload: schemas.ShoppingItemCreate, db: Session = Depends(get_db)):
    item = models.ShoppingItem(name=payload.name.strip(), category=payload.category)
    db.add(item)
    db.commit()
    return item


@app.delete("/api/shopping/bought", status_code=204)
def clear_bought(db: Session = Depends(get_db)):
    db.execute(delete(models.ShoppingItem).where(models.ShoppingItem.bought.is_(True)))
    db.commit()


def _get_item(db: Session, item_id: int) -> models.ShoppingItem:
    item = db.get(models.ShoppingItem, item_id)
    if item is None:
        raise HTTPException(404, "Nie znaleziono produktu")
    return item


@app.patch("/api/shopping/{item_id}", response_model=schemas.ShoppingItemOut)
def update_shopping(
    item_id: int, payload: schemas.ShoppingItemUpdate, db: Session = Depends(get_db)
):
    item = _get_item(db, item_id)
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(item, field, value.strip() if field == "name" else value)
    db.commit()
    return item


@app.delete("/api/shopping/{item_id}", status_code=204)
def delete_shopping(item_id: int, db: Session = Depends(get_db)):
    db.delete(_get_item(db, item_id))
    db.commit()


# ---------- Czynności ----------


def _interval_label(key: str) -> str:
    if key in PERIODIC_INTERVALS:
        return PERIODIC_INTERVALS[key][0]
    return DEADLINE_INTERVALS[key][0]


def _chore_out(chore: models.Chore, today: date) -> schemas.ChoreOut:
    st = chore_status(chore.name, chore.interval, chore.last_done, chore.created_on, today)
    return schemas.ChoreOut(
        id=chore.id,
        name=chore.name,
        interval=chore.interval,
        interval_label=_interval_label(chore.interval),
        last_done=chore.last_done,
        due_date=st.due_date,
        done=st.done,
        overdue=st.overdue,
    )


def _all_chores(db: Session) -> list[models.Chore]:
    return list(
        db.scalars(
            select(models.Chore).options(selectinload(models.Chore.logs)).order_by(models.Chore.id)
        ).all()
    )


def _get_chore(db: Session, chore_id: int) -> models.Chore:
    chore = db.get(models.Chore, chore_id)
    if chore is None:
        raise HTTPException(404, "Nie znaleziono czynności")
    return chore


@app.get("/api/intervals")
def intervals():
    return interval_options()


@app.get("/api/chores", response_model=list[schemas.ChoreOut])
def list_chores(db: Session = Depends(get_db), today: date = Depends(get_today)):
    return [_chore_out(c, today) for c in _all_chores(db)]


@app.post("/api/chores", response_model=schemas.ChoreOut, status_code=201)
def add_chore(
    payload: schemas.ChoreCreate,
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
):
    chore = models.Chore(name=payload.name.strip(), interval=payload.interval, created_on=today)
    db.add(chore)
    db.commit()
    db.refresh(chore)
    return _chore_out(chore, today)


@app.patch("/api/chores/{chore_id}", response_model=schemas.ChoreOut)
def update_chore(
    chore_id: int,
    payload: schemas.ChoreUpdate,
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
):
    chore = _get_chore(db, chore_id)
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(chore, field, value.strip() if field == "name" else value)
    db.commit()
    return _chore_out(chore, today)


@app.delete("/api/chores/{chore_id}", status_code=204)
def delete_chore(chore_id: int, db: Session = Depends(get_db)):
    db.delete(_get_chore(db, chore_id))
    db.commit()


@app.post("/api/chores/{chore_id}/done", response_model=schemas.ChoreOut)
def mark_done(chore_id: int, db: Session = Depends(get_db), today: date = Depends(get_today)):
    chore = _get_chore(db, chore_id)
    if chore.last_done != today:
        chore.logs.append(models.ChoreLog(done_on=today))
        db.commit()
    return _chore_out(chore, today)


@app.post("/api/chores/{chore_id}/undo", response_model=schemas.ChoreOut)
def undo_done(chore_id: int, db: Session = Depends(get_db), today: date = Depends(get_today)):
    """Cofa ostatnie odznaczenie (np. kliknięte przez pomyłkę)."""
    chore = _get_chore(db, chore_id)
    if chore.logs:
        db.delete(chore.logs[-1])
        db.commit()
        db.refresh(chore)
    return _chore_out(chore, today)


@app.get("/api/alerts", response_model=list[schemas.AlertOut])
def alerts(db: Session = Depends(get_db), today: date = Depends(get_today)):
    result = []
    for chore in _all_chores(db):
        st = chore_status(chore.name, chore.interval, chore.last_done, chore.created_on, today)
        if st.overdue:
            result.append(
                schemas.AlertOut(
                    chore_id=chore.id, title=st.alert_title, subtitle=st.alert_subtitle
                )
            )
    return result
