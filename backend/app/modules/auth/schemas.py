import re
import uuid
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

from app.modules.profiles.schemas import ProfileOut

_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _email(value: str) -> str:
    value = value.strip().lower()
    if len(value) > 254 or not _EMAIL.match(value):
        raise ValueError("Enter a valid email address.")
    return value


Email = Annotated[str, AfterValidator(_email)]
NewPassword = Annotated[
    str,
    StringConstraints(min_length=10, max_length=128),
    Field(description="10 to 128 characters."),
]


def _accepted(value: bool) -> bool:
    if not value:
        raise ValueError("This is required to create an account.")
    return value


Required = Annotated[bool, AfterValidator(_accepted)]


class RegisterIn(BaseModel):
    email: Email
    password: NewPassword
    age_confirmed: Required
    policies_accepted: Required


class LoginIn(BaseModel):
    email: Email
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class EmailIn(BaseModel):
    email: Email


class TokenIn(BaseModel):
    token: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class ResetIn(TokenIn):
    password: NewPassword


class Message(BaseModel):
    message: str


class AccountOut(BaseModel):
    id: uuid.UUID
    email: str
    email_verified: bool
    role: str


class SessionOut(BaseModel):
    """The signed-in person's own view. Includes private fields, so never use it for others."""

    user: AccountOut
    profile: ProfileOut | None
    csrf_token: str
    # Signing in reopened an account its owner had deleted.
    reopened: bool = False
