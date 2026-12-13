"""Request bodies."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, EmailStr, Field, StringConstraints, field_validator

from app.utils.urls import MAX_URL_LENGTH

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]
Url = Annotated[str, StringConstraints(max_length=MAX_URL_LENGTH)]


def _strong(value: str | None) -> str | None:
    if value is not None and not (
        any(c.isalpha() for c in value) and any(c.isdigit() for c in value)
    ):
        raise ValueError("Use at least one letter and one number.")
    return value


class RegisterIn(BaseModel):
    name: Name
    email: EmailStr
    password: Password

    _password = field_validator("password")(_strong)


class LoginIn(BaseModel):
    email: Annotated[str, StringConstraints(strip_whitespace=True, max_length=254)]
    password: Annotated[str, StringConstraints(max_length=128)]


class ProfileIn(BaseModel):
    name: Name | None = None
    current_password: str | None = Field(default=None, max_length=128)
    new_password: Password | None = None

    _password = field_validator("new_password")(_strong)


class DeleteAccountIn(BaseModel):
    password: Annotated[str, StringConstraints(max_length=128)]


class ScanIn(BaseModel):
    url: Url


class BulkScanIn(BaseModel):
    urls: list[Url] = Field(min_length=1, max_length=20)


class FeedbackIn(BaseModel):
    is_correct: bool
    comment: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None


class QuizAnswer(BaseModel):
    question_id: int
    answer: Literal["phishing", "legitimate"]


class QuizSubmitIn(BaseModel):
    answers: list[QuizAnswer] = Field(min_length=1, max_length=10)
