import os
from contextlib import asynccontextmanager
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, FastAPI, HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, selectinload

from . import models, schemas
from .auth import admin_router, current_user, ensure_admin, require_admin, require_login, seed_users
from .auth import router as auth_router
from .weather import router as weather_router
from .recipes import router as recipes_router, seed_recipes
from .live import broadcaster, publish_changes
from .live import router as live_router
from .constants import (
    CALENDAR_PEOPLE,
    NO_PERSON_COLOR,
    DEADLINE_INTERVALS,
    PERIODIC_INTERVALS,
    SHOPPING_CATEGORIES,
    interval_options,
    ONCE_INTERVAL,
    ONCE_LABEL,
)
from .database import Base, SessionLocal, add_missing_columns, engine, get_db
from .schedule import chore_status
from .seed import migrate_categories_v2, migrate_categories_v3, migrate_products_v4, seed, seed_products

TIMEZONE = ZoneInfo(os.getenv("APP_TIMEZONE", "Europe/Warsaw"))


def get_today() -> date:
    return datetime.now(TIMEZONE).date()


def get_now() -> datetime:
    return datetime.now(TIMEZONE)


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(engine)
    add_missing_columns(engine)
    with SessionLocal() as db:
        seed(db, get_today())
        seed_users(db)
        ensure_admin(db)
        seed_products(db)
        _backfill_known_products(db)
        migrate_categories_v2(db)
        migrate_categories_v3(db)
        migrate_products_v4(db)
        seed_recipes(db)
    yield
    broadcaster.close_all()


# Cała aplikacja tylko dla zalogowanych (wyjątki: auth.PUBLIC_PATHS).
app = FastAPI(title="Frog Home", lifespan=lifespan, dependencies=[Depends(require_login)])
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(weather_router)
app.include_router(recipes_router)
app.include_router(live_router)
# Po każdej udanej zmianie danych powiadamiamy otwarte karty (SSE).
app.middleware("http")(publish_changes)


@app.get("/api/health")
def health():
    return {"status": "ok"}


# ---------- Zakupy ----------


def _ordered_categories(db: Session) -> list[dict[str, str]]:
    positions = {row.key: row.position for row in db.scalars(select(models.CategoryOrder))}
    default = {c["key"]: i for i, c in enumerate(SHOPPING_CATEGORIES)}
    # Kategorie bez zapisanej pozycji (np. nowo dodane) trafiają na koniec, w domyślnej kolejności.
    return sorted(
        SHOPPING_CATEGORIES,
        key=lambda c: (c["key"] not in positions, positions.get(c["key"], 0), default[c["key"]]),
    )


@app.get("/api/categories")
def categories(db: Session = Depends(get_db)):
    return _ordered_categories(db)


@app.put("/api/categories/order")
def set_category_order(payload: schemas.CategoryOrderIn, db: Session = Depends(get_db)):
    db.execute(delete(models.CategoryOrder))
    db.add_all(models.CategoryOrder(key=k, position=i) for i, k in enumerate(payload.keys))
    db.commit()
    return _ordered_categories(db)


def _remember(db: Session, name: str, category: str, *, used: bool = True) -> None:
    """Zapamiętuje produkt (lub aktualizuje zapamiętany), żeby podpowiadać go przy wpisywaniu."""
    key = name.strip().lower()
    product = db.scalar(select(models.KnownProduct).where(models.KnownProduct.name_key == key))
    if product is None:
        product = models.KnownProduct(name_key=key, uses=0)
        db.add(product)
    product.name = name.strip()
    product.category = category
    if used:
        product.uses += 1
        product.last_used = func.now()


def _backfill_known_products(db: Session) -> None:
    """Produkty, które już są na liście, a nie zostały zapamiętane (np. sprzed tej funkcji)."""
    known = set(db.scalars(select(models.KnownProduct.name_key)))
    for item in db.scalars(select(models.ShoppingItem)):
        key = item.name.strip().lower()
        if key not in known:
            known.add(key)
            _remember(db, item.name, item.category)
    db.commit()


@app.get("/api/products", response_model=list[schemas.KnownProductOut])
def list_products(db: Session = Depends(get_db)):
    """Zapamiętane produkty, najczęściej używane na początku."""
    return db.scalars(
        select(models.KnownProduct).order_by(
            models.KnownProduct.uses.desc(), models.KnownProduct.last_used.desc()
        )
    ).all()


@app.delete("/api/products/{product_id}", status_code=204)
def forget_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(models.KnownProduct, product_id)
    if product is None:
        raise HTTPException(404, "Nie znaleziono produktu")
    db.delete(product)
    db.commit()


# ---------- Baza produktów (tylko administrator) ----------
admin_products = APIRouter(prefix="/api/admin/products", dependencies=[Depends(require_admin)])


def _product_or_404(db: Session, product_id: int) -> models.KnownProduct:
    product = db.get(models.KnownProduct, product_id)
    if product is None:
        raise HTTPException(404, "Nie znaleziono produktu")
    return product


def _check_product_name_free(db: Session, name: str, exclude_id: int | None = None) -> str:
    key = name.strip().lower()
    if not key:
        raise HTTPException(422, "Nazwa nie może być pusta")
    other = db.scalar(select(models.KnownProduct).where(models.KnownProduct.name_key == key))
    if other is not None and other.id != exclude_id:
        raise HTTPException(409, f"„{other.name}” już jest w bazie produktów")
    return key


@admin_products.get("", response_model=list[schemas.AdminProductOut])
def admin_list_products(db: Session = Depends(get_db)):
    """Cała baza podpowiedzi, alfabetycznie (sortowanie w Pythonie — polskie znaki)."""
    return sorted(db.scalars(select(models.KnownProduct)), key=lambda p: p.name_key)


@admin_products.post("", response_model=schemas.AdminProductOut, status_code=201)
def admin_add_product(payload: schemas.AdminProductCreate, db: Session = Depends(get_db)):
    key = _check_product_name_free(db, payload.name)
    product = models.KnownProduct(name_key=key, name=payload.name.strip(), category=payload.category, uses=0)
    db.add(product)
    db.commit()
    return product


@admin_products.patch("/{product_id}", response_model=schemas.AdminProductOut)
def admin_update_product(product_id: int, payload: schemas.AdminProductUpdate, db: Session = Depends(get_db)):
    product = _product_or_404(db, product_id)
    if payload.name is not None:
        product.name_key = _check_product_name_free(db, payload.name, exclude_id=product.id)
        product.name = payload.name.strip()
    if payload.category is not None:
        product.category = payload.category
    db.commit()
    return product


@admin_products.delete("/{product_id}", status_code=204)
def admin_delete_product(product_id: int, db: Session = Depends(get_db)):
    db.delete(_product_or_404(db, product_id))
    db.commit()


app.include_router(admin_products)


@app.get("/api/shopping", response_model=list[schemas.ShoppingItemOut])
def list_shopping(db: Session = Depends(get_db)):
    return db.scalars(
        select(models.ShoppingItem).order_by(
            models.ShoppingItem.bought, models.ShoppingItem.id.desc()
        )
    ).all()


@app.post("/api/shopping", response_model=schemas.ShoppingItemOut, status_code=201)
def add_shopping(payload: schemas.ShoppingItemCreate, db: Session = Depends(get_db)):
    name = payload.name.strip()
    item = _find_item_by_name(db, name)
    if item is not None and not item.bought:
        raise HTTPException(409, f"„{item.name}” już jest na liście")
    if item is not None:
        # Był już kupiony (leży w koszyku) — wraca na listę zamiast tworzyć duplikat.
        item.bought = False
        item.name = name
        item.category = payload.category
    else:
        item = models.ShoppingItem(name=name, category=payload.category)
        db.add(item)
    _remember(db, item.name, item.category)
    db.commit()
    return item


def _find_item_by_name(
    db: Session, name: str, exclude_id: int | None = None
) -> models.ShoppingItem | None:
    # Porównanie w Pythonie: lower() w SQLite nie obsługuje polskich znaków (Ł, Ż…).
    key = name.strip().lower()
    for item in db.scalars(select(models.ShoppingItem)):
        if item.id != exclude_id and item.name.strip().lower() == key:
            return item
    return None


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
    changes = payload.model_dump(exclude_none=True)
    if "name" in changes and _find_item_by_name(db, changes["name"], exclude_id=item_id):
        raise HTTPException(409, f"„{changes['name'].strip()}” już jest na liście")
    for field, value in changes.items():
        setattr(item, field, value.strip() if field == "name" else value)
    if "name" in changes or "category" in changes:
        _remember(db, item.name, item.category, used=False)
    db.commit()
    return item


@app.delete("/api/shopping/{item_id}", status_code=204)
def delete_shopping(item_id: int, db: Session = Depends(get_db)):
    db.delete(_get_item(db, item_id))
    db.commit()


# ---------- Czynności ----------


def _interval_label(key: str) -> str:
    if key == ONCE_INTERVAL:
        return ONCE_LABEL
    if key in PERIODIC_INTERVALS:
        return PERIODIC_INTERVALS[key][0]
    return DEADLINE_INTERVALS[key][0]


def _chore_out(chore: models.Chore, today: date) -> schemas.ChoreOut:
    st = _status(chore, today)
    return schemas.ChoreOut(
        id=chore.id,
        name=chore.name,
        interval=chore.interval,
        interval_label=_interval_label(chore.interval),
        last_done=chore.last_done,
        due_manual=chore.due_override is not None,
        person=chore.person,
        in_calendar=bool(chore.in_calendar),
        reminder_days=chore.reminder_days,
        due_date=st.due_date,
        done=st.done,
        overdue=st.overdue,
    )


def _status(chore: models.Chore, today: date):
    return chore_status(
        chore.name, chore.interval, chore.last_done, chore.created_on, today, chore.due_override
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
    chore = models.Chore(
        name=payload.name.strip(),
        interval=payload.interval,
        created_on=today,
        due_override=payload.due_date,
        person=payload.person,
        in_calendar=payload.in_calendar,
        reminder_days=payload.reminder_days,
    )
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
    changes = payload.model_dump(exclude_unset=True)
    for field in ("name", "interval", "in_calendar"):
        if changes.get(field) is not None:
            setattr(chore, field, changes[field].strip() if field == "name" else changes[field])
    if "due_date" in changes:
        chore.due_override = changes["due_date"]
    if "person" in changes:
        chore.person = changes["person"]
    if "reminder_days" in changes:
        chore.reminder_days = changes["reminder_days"]
    db.commit()
    return _chore_out(chore, today)


@app.delete("/api/chores/{chore_id}", status_code=204)
def delete_chore(chore_id: int, db: Session = Depends(get_db)):
    db.delete(_get_chore(db, chore_id))
    db.execute(delete(models.ReminderDismissal).filter_by(kind="chore", item_id=chore_id))
    db.commit()


@app.post("/api/chores/{chore_id}/done", response_model=schemas.ChoreOut)
def mark_done(chore_id: int, db: Session = Depends(get_db), today: date = Depends(get_today)):
    chore = _get_chore(db, chore_id)
    if chore.interval == ONCE_INTERVAL:
        # Jednorazowa: po wykonaniu znika z listy (razem z jej przypomnieniami).
        out = _chore_out(chore, today).model_copy(update={"done": True, "overdue": False, "last_done": today})
        db.delete(chore)
        db.execute(delete(models.ReminderDismissal).filter_by(kind="chore", item_id=chore_id))
        db.commit()
        return out
    if chore.last_done != today:
        # Ręczny termin dotyczył tego wykonania — dalej liczymy z interwału.
        chore.logs.append(
            models.ChoreLog(done_on=today, cleared_due_override=chore.due_override)
        )
        chore.due_override = None
        db.commit()
    elif chore.due_override is not None:
        chore.due_override = None
        db.commit()
    return _chore_out(chore, today)


@app.post("/api/chores/{chore_id}/undo", response_model=schemas.ChoreOut)
def undo_done(chore_id: int, db: Session = Depends(get_db), today: date = Depends(get_today)):
    """Cofa ostatnie odznaczenie (np. kliknięte przez pomyłkę)."""
    chore = _get_chore(db, chore_id)
    if chore.logs:
        last = chore.logs[-1]
        if last.cleared_due_override is not None:
            chore.due_override = last.cleared_due_override
        db.delete(last)
        db.commit()
        db.refresh(chore)
    return _chore_out(chore, today)


@app.get("/api/alerts", response_model=list[schemas.AlertOut])
def alerts(db: Session = Depends(get_db), today: date = Depends(get_today)):
    result = []
    for chore in _all_chores(db):
        st = _status(chore, today)
        if st.overdue:
            result.append(
                schemas.AlertOut(
                    chore_id=chore.id, title=st.alert_title, subtitle=st.alert_subtitle
                )
            )
    return result


# ---------- Przypomnienia ----------


def _days_phrase(days: int) -> str:
    if days == 0:
        return "Dziś"
    if days == 1:
        return "Jutro"
    return f"Za {days} dni"


def _reminder_subtitle(due: date, today: date, time: str | None = None) -> str:
    text = f"{_days_phrase((due - today).days)}, {due.day}.{due.month:02d}.{due.year}"
    return f"{text}, {time}" if time else text


def _person_color(person: str | None) -> str:
    return next((p["color"] for p in CALENDAR_PEOPLE if p["key"] == person), NO_PERSON_COLOR)


@app.get("/api/reminders", response_model=list[schemas.ReminderOut])
def reminders(
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
    user: models.User = Depends(current_user),
):
    """Przypomnienia od N dni przed terminem do dnia terminu (włącznie).

    „OK” zamyka przypomnienie tylko dla zalogowanego użytkownika.
    """
    dismissed = {
        (d.kind, d.item_id, d.due_date)
        for d in db.scalars(
            select(models.ReminderDismissal).where(models.ReminderDismissal.user_id == user.id)
        )
    }
    result = []
    events = db.scalars(
        select(models.CalendarEvent).where(
            models.CalendarEvent.reminder_days.is_not(None),
            models.CalendarEvent.start_date >= today,
        )
    )
    for ev in events:
        due = ev.start_date
        if (due - today).days <= ev.reminder_days and ("event", ev.id, due) not in dismissed:
            result.append(
                schemas.ReminderOut(
                    kind="event",
                    id=ev.id,
                    title=ev.title,
                    subtitle=_reminder_subtitle(due, today, ev.start_time),
                    color=_person_color(ev.person),
                    date=due,
                )
            )
    for chore in _all_chores(db):
        if not chore.reminder_days:
            continue
        st = _status(chore, today)
        due = st.due_date
        # Po terminie pokazuje się czerwony alert, więc przypomnienie znika.
        if due is None or st.overdue or not 0 <= (due - today).days <= chore.reminder_days:
            continue
        if ("chore", chore.id, due) in dismissed:
            continue
        result.append(
            schemas.ReminderOut(
                kind="chore",
                id=chore.id,
                title=chore.name,
                subtitle=_reminder_subtitle(due, today),
                color=_person_color(chore.person),
                date=due,
            )
        )
    result.sort(key=lambda r: r.date)
    return result


# ---------- Powiadomienia (aplikacja na telefon) ----------

NOTIFY_AT = time(9, 0)  # o tej godzinie przychodzą powiadomienia
NOTIFY_HORIZON_DAYS = 60
# Stałe identyfikatory: telefon podmienia całą listę przy każdej synchronizacji.
NOTIFY_ID_CHORE_DUE = 100_000
NOTIFY_ID_CHORE_REMINDER = 200_000
NOTIFY_ID_EVENT_REMINDER = 300_000


def _notify_at(day: date) -> datetime:
    return datetime.combine(day, NOTIFY_AT, TIMEZONE)


def _next_notify_slot(now: datetime) -> datetime:
    slot = _notify_at(now.date())
    return slot if slot > now else _notify_at(now.date() + timedelta(days=1))


@app.get("/api/notifications", response_model=list[schemas.NotificationOut])
def notifications(
    db: Session = Depends(get_db),
    now: datetime = Depends(get_now),
    user: models.User = Depends(current_user),
):
    """Plan powiadomień systemowych dla telefonu zalogowanego użytkownika.

    - czynność niewykonana: w dniu terminu o 9:00 (po terminie: najbliższa 9:00),
    - przypomnienie (czynność lub wydarzenie): N dni przed terminem o 9:00.
    Przypomnienia, których okno już trwa, są widoczne w aplikacji, więc ich nie planujemy.
    """
    today = now.date()
    horizon = today + timedelta(days=NOTIFY_HORIZON_DAYS)
    dismissed = {
        (d.kind, d.item_id, d.due_date)
        for d in db.scalars(
            select(models.ReminderDismissal).where(models.ReminderDismissal.user_id == user.id)
        )
    }
    result: list[schemas.NotificationOut] = []

    def reminder(kind: str, base_id: int, item_id: int, title: str, due: date, days: int, at_time=None):
        remind_day = due - timedelta(days=days)
        at = _notify_at(remind_day)
        if days and at > now and remind_day <= horizon and (kind, item_id, due) not in dismissed:
            result.append(
                schemas.NotificationOut(
                    id=base_id + item_id,
                    title=f"🔔 {title}",
                    body=_reminder_subtitle(due, remind_day, at_time),
                    at=at,
                )
            )

    for chore in _all_chores(db):
        st = _status(chore, today)
        if st.due_date is None:
            continue  # jednorazowa bez terminu — nie ma kiedy przypominać
        if not st.done and st.due_date <= horizon:
            at = max(_notify_at(st.due_date), _next_notify_slot(now))
            body = st.alert_subtitle if st.overdue or st.due_date < at.date() else "Termin: dziś"
            result.append(
                schemas.NotificationOut(
                    id=NOTIFY_ID_CHORE_DUE + chore.id, title=st.alert_title, body=body, at=at
                )
            )
        if chore.reminder_days and not st.overdue:
            reminder(
                "chore", NOTIFY_ID_CHORE_REMINDER, chore.id, chore.name, st.due_date, chore.reminder_days
            )

    events = db.scalars(
        select(models.CalendarEvent).where(
            models.CalendarEvent.reminder_days.is_not(None),
            models.CalendarEvent.start_date > today,
        )
    )
    for ev in events:
        reminder(
            "event", NOTIFY_ID_EVENT_REMINDER, ev.id, ev.title, ev.start_date, ev.reminder_days, ev.start_time
        )

    result.sort(key=lambda n: n.at)
    return result


@app.post("/api/reminders/{kind}/{item_id}/dismiss", status_code=204)
def dismiss_reminder(
    kind: str,
    item_id: int,
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
    user: models.User = Depends(current_user),
):
    """Zamyka przypomnienie dla obecnego terminu — tylko dla tego użytkownika.

    Po zmianie terminu pojawi się znowu.
    """
    if kind == "event":
        due = _get_event(db, item_id).start_date
    elif kind == "chore":
        due = _status(_get_chore(db, item_id), today).due_date
        if due is None:
            raise HTTPException(404, "Czynność nie ma terminu")
    else:
        raise HTTPException(404, "Nieznany rodzaj przypomnienia")
    key = dict(user_id=user.id, kind=kind, item_id=item_id, due_date=due)
    if db.scalar(select(models.ReminderDismissal.id).filter_by(**key)) is None:
        db.add(models.ReminderDismissal(**key))
        db.commit()


# ---------- Kalendarz ----------


@app.get("/api/calendar/people")
def calendar_people():
    return CALENDAR_PEOPLE


@app.get("/api/events", response_model=list[schemas.EventOut])
def list_events(
    start: date,
    end: date,
    db: Session = Depends(get_db),
    today: date = Depends(get_today),
):
    """Wydarzenia zahaczające o przedział [start, end] oraz terminy czynności „w kalendarzu”."""
    if end < start:
        raise HTTPException(422, "Koniec przedziału przed początkiem")
    events: list = list(_calendar_events(db, start, end))
    for chore in _all_chores(db):
        if not chore.in_calendar:
            continue
        due = _status(chore, today).due_date
        if due is not None and start <= due <= end:
            events.append(
                schemas.EventOut(
                    kind="chore",
                    id=chore.id,
                    title=chore.name,
                    person=chore.person,
                    start_date=due,
                    end_date=due,
                    start_time=None,
                    end_time=None,
                    note=_interval_label(chore.interval),
                    reminder_days=chore.reminder_days,
                )
            )
    return events


def _calendar_events(db: Session, start: date, end: date):
    return db.scalars(
        select(models.CalendarEvent)
        .where(models.CalendarEvent.start_date <= end, models.CalendarEvent.end_date >= start)
        .order_by(
            models.CalendarEvent.start_date,
            # Całodniowe (bez godziny) najpierw, potem wg godziny.
            models.CalendarEvent.start_time.is_not(None),
            models.CalendarEvent.start_time,
            models.CalendarEvent.id,
        )
    ).all()


def _get_event(db: Session, event_id: int) -> models.CalendarEvent:
    event = db.get(models.CalendarEvent, event_id)
    if event is None:
        raise HTTPException(404, "Nie znaleziono wydarzenia")
    return event


def _apply_event(event: models.CalendarEvent, payload: schemas.EventIn) -> None:
    for field, value in payload.model_dump().items():
        setattr(event, field, value.strip() if isinstance(value, str) else value)


@app.post("/api/events", response_model=schemas.EventOut, status_code=201)
def add_event(payload: schemas.EventIn, db: Session = Depends(get_db)):
    event = models.CalendarEvent()
    _apply_event(event, payload)
    db.add(event)
    db.commit()
    return event


@app.put("/api/events/{event_id}", response_model=schemas.EventOut)
def update_event(event_id: int, payload: schemas.EventIn, db: Session = Depends(get_db)):
    event = _get_event(db, event_id)
    _apply_event(event, payload)
    db.commit()
    return event


@app.delete("/api/events/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db)):
    db.delete(_get_event(db, event_id))
    db.execute(delete(models.ReminderDismissal).filter_by(kind="event", item_id=event_id))
    db.commit()
