"""Ustawienia aplikacji ze zmiennych środowiskowych (nazwy jak pola, wielkość liter dowolna)."""

from zoneinfo import ZoneInfo

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "sqlite:///./data/frog_home.db"
    app_timezone: str = "Europe/Warsaw"
    # 1 = ciasteczko logowania tylko przez HTTPS (ustaw, gdy aplikacja działa za HTTPS).
    cookie_secure: bool = False
    # Administrator tworzony na pustej bazie; nazwę i hasło zmienia się potem w aplikacji.
    initial_admin_username: str = "admin"
    initial_admin_password: str = "admin"

    @property
    def timezone(self) -> ZoneInfo:
        return ZoneInfo(self.app_timezone)


settings = Settings()
