"""Zarządzanie użytkownikami (administrator)."""

from pydantic import BaseModel

from .auth import NewPassword, Username


class UserCreateIn(BaseModel):
    username: Username
    password: str = NewPassword
    is_admin: bool = False


class UserUpdateIn(BaseModel):
    is_admin: bool


class AdminPasswordIn(BaseModel):
    new_password: str = NewPassword
