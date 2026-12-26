CREATE TABLE users (
  id            TEXT PRIMARY KEY,
  username      TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  created_at    TEXT NOT NULL
);

CREATE TABLE boards (
  id         TEXT PRIMARY KEY,
  user_id    TEXT NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
  created_at TEXT NOT NULL
);

CREATE TABLE columns (
  id       TEXT PRIMARY KEY,
  board_id TEXT NOT NULL REFERENCES boards(id) ON DELETE CASCADE,
  title    TEXT NOT NULL CHECK (length(trim(title)) > 0),
  position INTEGER NOT NULL,
  UNIQUE (board_id, position)
);

CREATE TABLE cards (
  id        TEXT PRIMARY KEY,
  column_id TEXT NOT NULL REFERENCES columns(id) ON DELETE CASCADE,
  title     TEXT NOT NULL CHECK (length(trim(title)) > 0),
  details   TEXT NOT NULL DEFAULT '',
  position  INTEGER NOT NULL
);

CREATE INDEX cards_column_position ON cards (column_id, position);
