"""Środowisko Alembica: połączenie z app.database, metadane z app.models."""

from alembic import context
from sqlalchemy import text

from app import models  # noqa: F401 — rejestruje tabele w Base.metadata
from app.database import Base, engine

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=str(engine.url), target_metadata=target_metadata, literal_binds=True, render_as_batch=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    # Testy mogą podać własny silnik (inna baza niż aplikacji).
    with context.config.attributes.get("engine", engine).connect() as connection:
        if connection.dialect.name == "sqlite":
            # Tryb batch SQLite przebudowuje tabele (kopia + DROP): z włączonymi kluczami obcymi
            # DROP skasowałby kaskadowo powiązane wiersze. Wyłączamy je na czas migracji.
            connection.execute(text("PRAGMA foreign_keys = OFF"))
            connection.commit()
        context.configure(connection=connection, target_metadata=target_metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()
        if connection.dialect.name == "sqlite":
            connection.execute(text("PRAGMA foreign_keys = ON"))
            connection.commit()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
