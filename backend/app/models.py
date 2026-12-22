from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class ShoppingItem(Base):
    __tablename__ = "shopping_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(40), default="inne")
    bought: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Chore(Base):
    __tablename__ = "chores"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    interval: Mapped[str] = mapped_column(String(40))
    created_on: Mapped[date] = mapped_column(Date)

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

    chore: Mapped[Chore] = relationship(back_populates="logs")
