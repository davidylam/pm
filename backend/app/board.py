import secrets
import sqlite3


class NotFound(Exception):
    pass


def _user_board_id(conn: sqlite3.Connection, user_id: str) -> str:
    row = conn.execute("SELECT id FROM boards WHERE user_id = ?", (user_id,)).fetchone()
    if row is None:
        raise NotFound("Board not found")
    return row["id"]


def _require_column(conn: sqlite3.Connection, user_id: str, column_id: str) -> None:
    row = conn.execute(
        """SELECT columns.id FROM columns
           JOIN boards ON boards.id = columns.board_id
           WHERE columns.id = ? AND boards.user_id = ?""",
        (column_id, user_id),
    ).fetchone()
    if row is None:
        raise NotFound("Column not found")


def _require_card(conn: sqlite3.Connection, user_id: str, card_id: str) -> sqlite3.Row:
    row = conn.execute(
        """SELECT cards.id, cards.column_id, cards.position FROM cards
           JOIN columns ON columns.id = cards.column_id
           JOIN boards ON boards.id = columns.board_id
           WHERE cards.id = ? AND boards.user_id = ?""",
        (card_id, user_id),
    ).fetchone()
    if row is None:
        raise NotFound("Card not found")
    return row


def get_board(conn: sqlite3.Connection, user_id: str) -> dict:
    board_id = _user_board_id(conn, user_id)
    column_rows = conn.execute(
        "SELECT id, title FROM columns WHERE board_id = ? ORDER BY position", (board_id,)
    ).fetchall()
    card_rows = conn.execute(
        """SELECT cards.id, cards.column_id, cards.title, cards.details
           FROM cards JOIN columns ON columns.id = cards.column_id
           WHERE columns.board_id = ?
           ORDER BY cards.column_id, cards.position""",
        (board_id,),
    ).fetchall()

    cards = {}
    card_ids_by_column: dict[str, list[str]] = {}
    for row in card_rows:
        cards[row["id"]] = {"id": row["id"], "title": row["title"], "details": row["details"]}
        card_ids_by_column.setdefault(row["column_id"], []).append(row["id"])

    columns = [
        {"id": row["id"], "title": row["title"], "cardIds": card_ids_by_column.get(row["id"], [])}
        for row in column_rows
    ]
    return {"columns": columns, "cards": cards}


def rename_column(conn: sqlite3.Connection, user_id: str, column_id: str, title: str) -> None:
    with conn:
        _require_column(conn, user_id, column_id)
        conn.execute("UPDATE columns SET title = ? WHERE id = ?", (title, column_id))


def create_card(
    conn: sqlite3.Connection, user_id: str, column_id: str, title: str, details: str
) -> None:
    with conn:
        _require_column(conn, user_id, column_id)
        (count,) = conn.execute(
            "SELECT count(*) FROM cards WHERE column_id = ?", (column_id,)
        ).fetchone()
        conn.execute(
            "INSERT INTO cards (id, column_id, title, details, position) VALUES (?, ?, ?, ?, ?)",
            (f"card-{secrets.token_hex(4)}", column_id, title, details, count),
        )


def update_card(
    conn: sqlite3.Connection,
    user_id: str,
    card_id: str,
    title: str | None,
    details: str | None,
) -> None:
    with conn:
        _require_card(conn, user_id, card_id)
        if title is not None:
            conn.execute("UPDATE cards SET title = ? WHERE id = ?", (title, card_id))
        if details is not None:
            conn.execute("UPDATE cards SET details = ? WHERE id = ?", (details, card_id))


def delete_card(conn: sqlite3.Connection, user_id: str, card_id: str) -> None:
    with conn:
        card = _require_card(conn, user_id, card_id)
        conn.execute("DELETE FROM cards WHERE id = ?", (card_id,))
        conn.execute(
            "UPDATE cards SET position = position - 1 WHERE column_id = ? AND position > ?",
            (card["column_id"], card["position"]),
        )


def move_card(
    conn: sqlite3.Connection, user_id: str, card_id: str, column_id: str, index: int
) -> None:
    """Move a card to column_id at index. Indexes past the end place the card last."""
    with conn:
        card = _require_card(conn, user_id, card_id)
        _require_column(conn, user_id, column_id)

        # Take the card out of its column first. Position -1 keeps it out of
        # the renumbering below.
        conn.execute("UPDATE cards SET position = -1 WHERE id = ?", (card_id,))
        conn.execute(
            "UPDATE cards SET position = position - 1 WHERE column_id = ? AND position > ?",
            (card["column_id"], card["position"]),
        )

        (count,) = conn.execute(
            "SELECT count(*) FROM cards WHERE column_id = ? AND position >= 0", (column_id,)
        ).fetchone()
        target = min(index, count)
        conn.execute(
            "UPDATE cards SET position = position + 1 WHERE column_id = ? AND position >= ?",
            (column_id, target),
        )
        conn.execute(
            "UPDATE cards SET column_id = ?, position = ? WHERE id = ?",
            (column_id, target, card_id),
        )
