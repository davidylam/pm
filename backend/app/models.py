from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

ColumnTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
CardTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Details = Annotated[str, StringConstraints(strip_whitespace=True, max_length=5000)]


class LoginRequest(BaseModel):
    username: str
    password: str


class ColumnUpdate(BaseModel):
    title: ColumnTitle


class CardCreate(BaseModel):
    column_id: str
    title: CardTitle
    details: Details = ""


class CardUpdate(BaseModel):
    title: CardTitle | None = None
    details: Details | None = None


class CardMove(BaseModel):
    column_id: str
    index: int = Field(ge=0)
