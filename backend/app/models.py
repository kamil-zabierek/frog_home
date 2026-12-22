from datetime import date, datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, Integer, LargeBinary, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .constants import DEFAULT_CATEGORY
from .database import Base


class ShoppingItem(Base):
    __tablename__ = "shopping_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(40), default=DEFAULT_CATEGORY)
    bought: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class KnownProduct(Base):
    """Produkt dodany kiedyś do listy zakupów — źródło podpowiedzi przy wpisywaniu."""

    __tablename__ = "known_products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Nazwa znormalizowana (małe litery, bez spacji na brzegach) — unikalność bez względu na wielkość liter.
    name_key: Mapped[str] = mapped_column(String(200), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(40), default=DEFAULT_CATEGORY)
    uses: Mapped[int] = mapped_column(Integer, default=0)
    last_used: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class CategoryOrder(Base):
    """Kolejność kategorii ustawiona przez użytkownika (przeciąganie)."""

    __tablename__ = "category_order"

    key: Mapped[str] = mapped_column(String(40), primary_key=True)
    position: Mapped[int] = mapped_column(Integer)


class Chore(Base):
    __tablename__ = "chores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    interval: Mapped[str] = mapped_column(String(40))
    created_on: Mapped[date] = mapped_column(Date)
    # Termin ustawiony ręcznie (zamiast wyliczonego z interwału); kasowany po wykonaniu.
    due_override: Mapped[date | None] = mapped_column(Date, nullable=True)
    # Kategoria z kalendarza (osoba) — opcjonalna.
    person: Mapped[str | None] = mapped_column(String(40), nullable=True)
    # Pokazuj termin czynności w kalendarzu.
    in_calendar: Mapped[bool] = mapped_column(Boolean, default=False)
    # Przypomnienie N dni przed terminem (1/3/5/7/14).
    reminder_days: Mapped[int | None] = mapped_column(Integer, nullable=True)

    logs: Mapped[list["ChoreLog"]] = relationship(
        back_populates="chore",
        cascade="all, delete-orphan",
        order_by="ChoreLog.done_on",
    )

    @property
    def last_done(self) -> date | None:
        return self.logs[-1].done_on if self.logs else None


class ChoreLog(Base):
    __tablename__ = "chore_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    chore_id: Mapped[int] = mapped_column(ForeignKey("chores.id", ondelete="CASCADE"))
    done_on: Mapped[date] = mapped_column(Date)
    # Ręczny termin skasowany przez to wykonanie — przywracany przy cofnięciu.
    cleared_due_override: Mapped[date | None] = mapped_column(Date, nullable=True)

    chore: Mapped[Chore] = relationship(back_populates="logs")


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    person: Mapped[str] = mapped_column(String(40))
    start_date: Mapped[date] = mapped_column(Date, index=True)
    # Ostatni dzień wydarzenia (dla kilkudniowych); dla jednodniowych równy start_date.
    end_date: Mapped[date] = mapped_column(Date, index=True)
    # "HH:MM"; brak = wydarzenie całodniowe.
    start_time: Mapped[str | None] = mapped_column(String(5), nullable=True)
    end_time: Mapped[str | None] = mapped_column(String(5), nullable=True)
    note: Mapped[str] = mapped_column(String(1000), default="")
    # Przypomnienie N dni przed początkiem (1/3/5/7/14).
    reminder_days: Mapped[int | None] = mapped_column(Integer, nullable=True)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String(60), unique=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    # Administrator zarządza użytkownikami, bazą produktów i lokalizacją pogody.
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)


class UserSession(Base):
    """Sesja logowania; w ciasteczku jest losowy token, w bazie tylko jego skrót."""

    __tablename__ = "user_sessions"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    last_seen: Mapped[datetime] = mapped_column(DateTime)

    user: Mapped[User] = relationship()


class ReminderDismissal(Base):
    """Użytkownik zamknął przypomnienie (OK) dla danego terminu — inni nadal je widzą."""

    __tablename__ = "reminder_dismissals"
    __table_args__ = (UniqueConstraint("user_id", "kind", "item_id", "due_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(10))  # "event" | "chore"
    item_id: Mapped[int] = mapped_column(Integer)
    due_date: Mapped[date] = mapped_column(Date)


class AppSetting(Base):
    """Proste ustawienia aplikacji klucz → wartość (JSON), np. lokalizacja pogody."""

    __tablename__ = "app_settings"

    key: Mapped[str] = mapped_column(String(80), primary_key=True)
    value: Mapped[str] = mapped_column(String(2000))


class Recipe(Base):
    """Przepis: kategoria, opcjonalne zdjęcie, lista składników i kroki."""

    __tablename__ = "recipes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(40))
    servings: Mapped[str | None] = mapped_column(String(60), nullable=True)
    source: Mapped[str | None] = mapped_column(String(500), nullable=True)
    ingredients: Mapped[list] = mapped_column(JSON, default=list)
    steps: Mapped[list] = mapped_column(JSON, default=list)
    # Zdjęcie trzymane w bazie (zmniejszone w przeglądarce) — kopia bazy obejmuje też zdjęcia.
    image: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    image_type: Mapped[str | None] = mapped_column(String(40), nullable=True)
    image_version: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class RecipeCategory(Base):
    """Kategoria przepisów — edytowalna w aplikacji; stan początkowy z recipe_categories.json."""

    __tablename__ = "recipe_categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Stały identyfikator zapisany w przepisach (Recipe.category); nie zmienia się przy edycji nazwy.
    key: Mapped[str] = mapped_column(String(40), unique=True)
    label: Mapped[str] = mapped_column(String(80))
    # Pokazywane na kafelku przepisu bez zdjęcia.
    emoji: Mapped[str] = mapped_column(String(16))
    position: Mapped[int] = mapped_column(Integer, default=0)
