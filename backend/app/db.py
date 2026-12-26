import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.auth import hash_password
from app.seed import BOARD_ID, CARDS, COLUMNS, PASSWORD, USER_ID, USERNAME

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


def connect(db_path: Path) -> sqlite3.Connection:
    # FastAPI may run a request's dependency and handler on different threads.
    # Each connection is used by one request at a time, so sharing it is safe.
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path: Path) -> None:
    """Create the schema and demo data if the database has no tables yet."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = connect(db_path)
    try:
        has_tables = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'users'"
        ).fetchone()
        if has_tables:
            return
        # isolation_level None: we manage the transaction ourselves so the
        # schema and seed data are created together or not at all.
        conn.isolation_level = None
        conn.execute("BEGIN")
        try:
            for statement in SCHEMA_PATH.read_text(encoding="utf-8").split(";"):
                if statement.strip():
                    conn.execute(statement)
            _seed(conn)
            conn.execute("COMMIT")
        except Exception:
            conn.execute("ROLLBACK")
            raise
    finally:
        conn.close()


def _seed(conn: sqlite3.Connection) -> None:
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO users (id, username, password_hash, created_at) VALUES (?, ?, ?, ?)",
        (USER_ID, USERNAME, hash_password(PASSWORD), now),
    )
    conn.execute(
        "INSERT INTO boards (id, user_id, created_at) VALUES (?, ?, ?)",
        (BOARD_ID, USER_ID, now),
    )
    for position, (column_id, title, card_ids) in enumerate(COLUMNS):
        conn.execute(
            "INSERT INTO columns (id, board_id, title, position) VALUES (?, ?, ?, ?)",
            (column_id, BOARD_ID, title, position),
        )
        for card_position, card_id in enumerate(card_ids):
            card_title, details = CARDS[card_id]
            conn.execute(
                "INSERT INTO cards (id, column_id, title, details, position) VALUES (?, ?, ?, ?, ?)",
                (card_id, column_id, card_title, details, card_position),
            )
