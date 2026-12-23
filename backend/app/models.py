from datetime import date, datetime, time

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    LargeBinary,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from .constants import DEFAULT_CATEGORY
from .database import Base
from .text import normalize_key

# Klucze `*_key` (nazwa znormalizowana, unikalna) ustawiają się same przy przypisaniu nazwy.


class ShoppingItem(Base):
    __tablename__ = "shopping_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    name_key: Mapped[str] = mapped_column(String(200), unique=True)
    category: Mapped[str] = mapped_column(String(40), default=DEFAULT_CATEGORY)
    bought: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    @validates("name")
    def _sync_key(self, _field: str, value: str) -> str:
        self.name_key = normalize_key(value)
        return value


class KnownProduct(Base):
    """Produkt z bazy podpowiedzi przy wpisywaniu (wgrany na start albo dodany kiedyś do listy)."""

    __tablename__ = "known_products"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    name_key: Mapped[str] = mapped_column(String(200), unique=True)
    category: Mapped[str] = mapped_column(String(40), default=DEFAULT_CATEGORY)
    uses: Mapped[int] = mapped_column(default=0)
    last_used: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    @validates("name")
    def _sync_key(self, _field: str, value: str) -> str:
        self.name_key = normalize_key(value)
        return value


class CategoryOrder(Base):
    """Kolejność kategorii zakupów ustawiona przez użytkownika (przeciąganie)."""

    __tablename__ = "category_order"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    position: Mapped[int]


class Chore(Base):
    __tablename__ = "chores"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    interval: Mapped[str] = mapped_column(String(40))
    created_on: Mapped[date]
    # Termin ustawiony ręcznie (zamiast wyliczonego z interwału); kasowany po wykonaniu.
    due_override: Mapped[date | None]
    # Kategoria z kalendarza (osoba) — opcjonalna.
    person: Mapped[str | None] = mapped_column(String(40))
    # Pokazuj termin czynności w kalendarzu.
    in_calendar: Mapped[bool] = mapped_column(default=False)
    # Przypomnienie N dni przed terminem (wartości z reminder_options.json).
    reminder_days: Mapped[int | None]

    logs: Mapped[list["ChoreLog"]] = relationship(
        back_populates="chore",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by="ChoreLog.done_on",
    )

    @property
    def last_done(self) -> date | None:
        return self.logs[-1].done_on if self.logs else None


class ChoreLog(Base):
    __tablename__ = "chore_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    chore_id: Mapped[int] = mapped_column(ForeignKey("chores.id", ondelete="CASCADE"), index=True)
    done_on: Mapped[date]
    # Ręczny termin skasowany przez to wykonanie — przywracany przy cofnięciu.
    cleared_due_override: Mapped[date | None]

    chore: Mapped[Chore] = relationship(back_populates="logs")


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    person: Mapped[str] = mapped_column(String(40))
    start_date: Mapped[date] = mapped_column(index=True)
    # Ostatni dzień wydarzenia (dla kilkudniowych); dla jednodniowych równy start_date.
    end_date: Mapped[date] = mapped_column(index=True)
    # Brak godziny = wydarzenie całodniowe.
    start_time: Mapped[time | None]
    end_time: Mapped[time | None]
    note: Mapped[str] = mapped_column(String(1000), default="")
    # Przypomnienie N dni przed początkiem (wartości z reminder_options.json).
    reminder_days: Mapped[int | None]
    # Powtarzanie: klucz interwału okresowego z chore_intervals.json (co tydzień, co miesiąc…);
    # brak = jednorazowe. Daty start/end to pierwsze wystąpienie.
    recurrence: Mapped[str | None] = mapped_column(String(40))
    # Ostatni dzień, w którym może zacząć się kolejne wystąpienie (brak = bez końca).
    repeat_until: Mapped[date | None]


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(60))
    username_key: Mapped[str] = mapped_column(String(60), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    # Administrator zarządza użytkownikami, bazą produktów i lokalizacją pogody.
    is_admin: Mapped[bool] = mapped_column(default=False)

    @validates("username")
    def _sync_key(self, _field: str, value: str) -> str:
        self.username_key = normalize_key(value)
        return value


class UserSession(Base):
    """Sesja logowania; w ciasteczku jest losowy token, w bazie tylko jego skrót."""

    __tablename__ = "user_sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    last_seen: Mapped[datetime] = mapped_column(DateTime)

    user: Mapped[User] = relationship()


class ReminderDismissal(Base):
    """Użytkownik zamknął przypomnienie (OK) dla danego terminu — inni nadal je widzą.

    Dotyczy dokładnie jednej czynności albo jednego wydarzenia; znika razem z nimi.
    """

    __tablename__ = "reminder_dismissals"
    __table_args__ = (
        CheckConstraint("(chore_id IS NULL) <> (event_id IS NULL)", name="one_target"),
        UniqueConstraint("user_id", "chore_id", "due_date"),
        UniqueConstraint("user_id", "event_id", "due_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    chore_id: Mapped[int | None] = mapped_column(ForeignKey("chores.id", ondelete="CASCADE"), index=True)
    event_id: Mapped[int | None] = mapped_column(ForeignKey("calendar_events.id", ondelete="CASCADE"), index=True)
    due_date: Mapped[date]


class AppSetting(Base):
    """Proste ustawienia aplikacji klucz → wartość (JSON), np. lokalizacja pogody."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[dict] = mapped_column(JSON)


class RecipeCategory(Base):
    """Kategoria przepisów — edytowalna w aplikacji; stan początkowy z recipe_categories.json."""

    __tablename__ = "recipe_categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Stały identyfikator w adresach API; nie zmienia się przy edycji nazwy.
    key: Mapped[str] = mapped_column(String(40), unique=True)
    label: Mapped[str] = mapped_column(String(80))
    label_key: Mapped[str] = mapped_column(String(80), unique=True)
    # Pokazywane na kafelku przepisu bez zdjęcia.
    emoji: Mapped[str] = mapped_column(String(16))
    position: Mapped[int] = mapped_column(default=0)

    @validates("label")
    def _sync_key(self, _field: str, value: str) -> str:
        self.label_key = normalize_key(value)
        return value


class Recipe(Base):
    """Przepis: kategoria, opcjonalne zdjęcie, lista składników i kroki."""

    __tablename__ = "recipes"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    # RESTRICT: kategorii z przepisami nie da się usunąć.
    category_id: Mapped[int] = mapped_column(ForeignKey("recipe_categories.id", ondelete="RESTRICT"), index=True)
    servings: Mapped[str | None] = mapped_column(String(60))
    source: Mapped[str | None] = mapped_column(String(500))
    ingredients: Mapped[list[str]] = mapped_column(JSON, default=list)
    steps: Mapped[list[str]] = mapped_column(JSON, default=list)
    # Zdjęcie trzymane w bazie (zmniejszone w przeglądarce) — kopia bazy obejmuje też zdjęcia.
    image: Mapped[bytes | None] = mapped_column(LargeBinary)
    image_type: Mapped[str | None] = mapped_column(String(40))
    image_version: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    category: Mapped[RecipeCategory] = relationship(lazy="joined")
