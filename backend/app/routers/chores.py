"""Czynności domowe: lista, dodawanie, edycja, wykonanie i cofnięcie, alerty po terminie."""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from .. import models
from ..clock import get_today
from ..constants import INTERVALS, interval_options
from ..database import get_db, get_or_404
from ..schemas.chores import AlertOut, ChoreCreate, ChoreOut, ChoreUpdate
from ..services import chores

router = APIRouter(prefix="/api", tags=["chores"])

NOT_FOUND = "Nie znaleziono czynności"


@router.get("/intervals")
def intervals():
    return interval_options()


@router.get("/chores", response_model=list[ChoreOut])
def list_chores(db: Session = Depends(get_db), today: date = Depends(get_today)):
    return [chores.to_out(c, today) for c in chores.all_chores(db)]


@router.post("/chores", response_model=ChoreOut, status_code=201)
def add_chore(payload: ChoreCreate, db: Session = Depends(get_db), today: date = Depends(get_today)):
    chore = models.Chore(
        name=payload.name,
        interval=payload.interval,
        created_on=today,
        due_override=payload.due_date,
        person=payload.person,
        in_calendar=payload.in_calendar,
        reminder_days=payload.reminder_days,
        logs=[],
    )
    db.add(chore)
    db.commit()
    return chores.to_out(chore, today)


@router.patch("/chores/{chore_id}", response_model=ChoreOut)
def update_chore(
    chore_id: int,
    payload: ChoreUpdate,
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
):
    chore = get_or_404(db, models.Chore, chore_id, NOT_FOUND)
    changes = payload.model_dump(exclude_unset=True)
    # Pola wymagane: null = bez zmian. Pola opcjonalne: null = wyczyść.
    for field in ("name", "interval", "in_calendar"):
        if changes.get(field) is not None:
            setattr(chore, field, changes[field])
    if "due_date" in changes:
        chore.due_override = changes["due_date"]
    for field in ("person", "reminder_days"):
        if field in changes:
            setattr(chore, field, changes[field])
    db.commit()
    return chores.to_out(chore, today)


@router.delete("/chores/{chore_id}", status_code=204)
def delete_chore(chore_id: int, db: Session = Depends(get_db)):
    # Historia wykonań i zamknięte przypomnienia znikają kaskadowo.
    db.delete(get_or_404(db, models.Chore, chore_id, NOT_FOUND))
    db.commit()


@router.post("/chores/{chore_id}/done", response_model=ChoreOut)
def mark_done(chore_id: int, db: Session = Depends(get_db), today: date = Depends(get_today)):
    chore = get_or_404(db, models.Chore, chore_id, NOT_FOUND)
    if INTERVALS[chore.interval].is_once:
        # Jednorazowa: po wykonaniu znika z listy (razem z jej przypomnieniami).
        out = chores.to_out(chore, today).model_copy(update={"done": True, "overdue": False, "last_done": today})
        db.delete(chore)
        db.commit()
        return out
    if chore.last_done != today:
        # Ręczny termin dotyczył tego wykonania — dalej liczymy z interwału.
        chore.logs.append(models.ChoreLog(done_on=today, cleared_due_override=chore.due_override))
    chore.due_override = None
    db.commit()
    return chores.to_out(chore, today)


@router.post("/chores/{chore_id}/undo", response_model=ChoreOut)
def undo_done(chore_id: int, db: Session = Depends(get_db), today: date = Depends(get_today)):
    """Cofa ostatnie odznaczenie (np. kliknięte przez pomyłkę)."""
    chore = get_or_404(db, models.Chore, chore_id, NOT_FOUND)
    if chore.logs:
        last = chore.logs.pop()
        if last.cleared_due_override is not None:
            chore.due_override = last.cleared_due_override
        db.commit()
    return chores.to_out(chore, today)


@router.get("/alerts", response_model=list[AlertOut])
def alerts(db: Session = Depends(get_db), today: date = Depends(get_today)):
    return [
        AlertOut(chore_id=item.chore.id, title=item.status.alert_title, subtitle=item.status.alert_subtitle)
        for item in chores.with_status(db, today)
        if item.status.overdue
    ]
