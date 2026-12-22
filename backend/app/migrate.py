"""Migracje schematu bazy (Alembic, katalog app/migrations).

Nowa migracja po zmianie modeli (w katalogu backend/):
    alembic revision --autogenerate -m "opis zmiany"
"""

from pathlib import Path

from alembic import command
from alembic.config import Config

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"


def alembic_config() -> Config:
    config = Config()
    config.set_main_option("script_location", str(MIGRATIONS_DIR))
    return config


def upgrade() -> None:
    command.upgrade(alembic_config(), "head")
