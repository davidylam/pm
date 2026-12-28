import json
import sqlite3
from typing import Annotated, Literal

from pydantic import BaseModel, Field, TypeAdapter, ValidationError

from app import ai, board
from app.models import CardTitle, ChatTurn, ColumnTitle, Details

# Models describe the JSON the AI must return. Plain types (no length limits)
# keep the schema within what structured outputs accept; validate_update checks
# the limits with the same types the API uses.


class CreateCard(BaseModel):
    type: Literal["create_card"]
    column_id: str
    title: str
    details: str


class UpdateCard(BaseModel):
    type: Literal["update_card"]
    card_id: str
    title: str | None
    details: str | None


class MoveCard(BaseModel):
    type: Literal["move_card"]
    card_id: str
    column_id: str
    index: int


class DeleteCard(BaseModel):
    type: Literal["delete_card"]
    card_id: str


class RenameColumn(BaseModel):
    type: Literal["rename_column"]
    column_id: str
    title: str


Operation = Annotated[
    CreateCard | UpdateCard | MoveCard | DeleteCard | RenameColumn,
    Field(discriminator="type"),
]


class BoardUpdate(BaseModel):
    operations: list[Operation]


class AssistantReply(BaseModel):
    message: str
    board_update: BoardUpdate | None


RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "kanban_reply",
        "strict": True,
        "schema": AssistantReply.model_json_schema(),
    },
}

SYSTEM_PROMPT = """You are the assistant inside a Kanban board app. The current board is below as JSON.

Reply with JSON:
- "message": your answer to the user, short and plain. No emojis.
- "board_update": null unless the user asks you to change the board. Otherwise an object with "operations", a list of changes applied in order.

Operation types:
- create_card: column_id, title, details (use "" for no details)
- update_card: card_id, title (or null to keep), details (or null to keep)
- move_card: card_id, column_id, index (0-based position in the target column)
- delete_card: card_id
- rename_column: column_id, title

Only use card and column IDs that appear in the board. Titles must not be blank. Cards created in this reply cannot be referred to in the same reply.

Current board:
"""


def build_messages(board: dict, history: list[ChatTurn], message: str) -> list[dict]:
    system = SYSTEM_PROMPT + json.dumps(board, indent=2)
    return (
        [{"role": "system", "content": system}]
        + [{"role": turn.role, "content": turn.content} for turn in history]
        + [{"role": "user", "content": message}]
    )


def parse_reply(text: str) -> AssistantReply:
    try:
        return AssistantReply.model_validate_json(text)
    except ValidationError:
        raise ai.AIError("AI reply was not valid") from None


def validate_update(board: dict, update: BoardUpdate) -> None:
    """Reject the whole update if any reference or value is invalid."""
    card_ids = set(board["cards"])
    column_ids = {column["id"] for column in board["columns"]}
    title_checks = {"card": TypeAdapter(CardTitle), "column": TypeAdapter(ColumnTitle)}
    details_check = TypeAdapter(Details)

    def check_card(card_id: str) -> None:
        if card_id not in card_ids:
            raise ai.AIError(f"AI referred to unknown card {card_id}")

    def check_column(column_id: str) -> None:
        if column_id not in column_ids:
            raise ai.AIError(f"AI referred to unknown column {column_id}")

    def check_title(kind: str, title: str) -> None:
        try:
            title_checks[kind].validate_python(title)
        except ValidationError:
            raise ai.AIError(f"AI gave an invalid {kind} title") from None

    for op in update.operations:
        if isinstance(op, CreateCard):
            check_column(op.column_id)
            check_title("card", op.title)
            details_check.validate_python(op.details)
        elif isinstance(op, UpdateCard):
            check_card(op.card_id)
            if op.title is not None:
                check_title("card", op.title)
            if op.details is not None:
                details_check.validate_python(op.details)
        elif isinstance(op, MoveCard):
            check_card(op.card_id)
            check_column(op.column_id)
            if op.index < 0:
                raise ai.AIError("AI gave a negative index")
        elif isinstance(op, DeleteCard):
            check_card(op.card_id)
        elif isinstance(op, RenameColumn):
            check_column(op.column_id)
            check_title("column", op.title)


def ask(current: dict, history: list[ChatTurn], message: str) -> AssistantReply:
    text = ai.chat(build_messages(current, history, message), response_format=RESPONSE_FORMAT)
    reply = parse_reply(text)
    if reply.board_update is not None:
        validate_update(current, reply.board_update)
    return reply


def apply_update(conn: sqlite3.Connection, user_id: str, update: BoardUpdate) -> None:
    """Apply every operation in one transaction. Any failure rolls back all of them."""
    with conn:
        for op in update.operations:
            if isinstance(op, CreateCard):
                board.create_card(conn, user_id, op.column_id, op.title, op.details)
            elif isinstance(op, UpdateCard):
                board.update_card(conn, user_id, op.card_id, op.title, op.details)
            elif isinstance(op, MoveCard):
                board.move_card(conn, user_id, op.card_id, op.column_id, op.index)
            elif isinstance(op, DeleteCard):
                board.delete_card(conn, user_id, op.card_id)
            elif isinstance(op, RenameColumn):
                board.rename_column(conn, user_id, op.column_id, op.title)
