from pydantic import BaseModel, ConfigDict, Field

from .common import text

Username = text(60)
NewPassword = Field(min_length=6, max_length=200)


class LoginIn(BaseModel):
    username: Username
    password: str = Field(min_length=1, max_length=200)


class UsernameIn(BaseModel):
    username: Username


class PasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=200)
    new_password: str = NewPassword


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    is_admin: bool
