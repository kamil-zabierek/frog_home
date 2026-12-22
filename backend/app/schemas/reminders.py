from datetime import date, datetime

from pydantic import BaseModel

from .common import ItemKind


class ReminderOut(BaseModel):
    kind: ItemKind
    id: int
    title: str
    subtitle: str
    color: str
    date: date  # termin, którego dotyczy przypomnienie (do zamknięcia)


class NotificationOut(BaseModel):
    """Powiadomienie systemowe zaplanowane na telefonie."""

    id: int  # stały identyfikator powiadomienia na telefonie
    title: str
    body: str
    at: datetime  # kiedy pokazać (ze strefą czasową)
