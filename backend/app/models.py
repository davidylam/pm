from typing import Annotated, Literal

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


class ChatTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=5000)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    history: list[ChatTurn] = Field(default_factory=list, max_length=50)
