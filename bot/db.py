"""Хранилище на SQLite: игры, участники и результаты жеребьёвки."""

import secrets
import sqlite3
import string
from contextlib import contextmanager
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "santa.sqlite3"


@contextmanager
def _session():
    """Короткоживущее подключение: коммитит при успехе и всегда закрывается."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with _session() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS games (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                code         TEXT UNIQUE NOT NULL,
                title        TEXT NOT NULL,
                organizer_id INTEGER NOT NULL,
                is_drawn     INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS participants (
                game_id      INTEGER NOT NULL REFERENCES games(id),
                user_id      INTEGER NOT NULL,
                display_name TEXT NOT NULL,
                PRIMARY KEY (game_id, user_id)
            );
            CREATE TABLE IF NOT EXISTS assignments (
                game_id     INTEGER NOT NULL REFERENCES games(id),
                giver_id    INTEGER NOT NULL,
                receiver_id INTEGER NOT NULL,
                PRIMARY KEY (game_id, giver_id)
            );
            """
        )


def _unique_code(conn, length=6):
    alphabet = string.ascii_uppercase + string.digits
    while True:
        code = "".join(secrets.choice(alphabet) for _ in range(length))
        if not conn.execute("SELECT 1 FROM games WHERE code = ?", (code,)).fetchone():
            return code


def create_game(title, organizer_id, organizer_name):
    """Создаёт игру, добавляет организатора первым участником, возвращает код для входа."""
    with _session() as conn:
        code = _unique_code(conn)
        cur = conn.execute(
            "INSERT INTO games (code, title, organizer_id) VALUES (?, ?, ?)",
            (code, title, organizer_id),
        )
        conn.execute(
            "INSERT INTO participants (game_id, user_id, display_name) VALUES (?, ?, ?)",
            (cur.lastrowid, organizer_id, organizer_name),
        )
    return code


def get_active_game_by_organizer(organizer_id):
    with _session() as conn:
        return conn.execute(
            "SELECT * FROM games WHERE organizer_id = ? AND is_drawn = 0 "
            "ORDER BY id DESC LIMIT 1",
            (organizer_id,),
        ).fetchone()


def get_game_by_code(code):
    with _session() as conn:
        return conn.execute("SELECT * FROM games WHERE code = ?", (code,)).fetchone()


def add_participant(game_id, user_id, display_name):
    """Добавляет участника; True — если добавлен, False — если уже в игре."""
    with _session() as conn:
        try:
            conn.execute(
                "INSERT INTO participants (game_id, user_id, display_name) "
                "VALUES (?, ?, ?)",
                (game_id, user_id, display_name),
            )
            return True
        except sqlite3.IntegrityError:
            return False


def get_participants(game_id):
    with _session() as conn:
        return conn.execute(
            "SELECT user_id, display_name FROM participants WHERE game_id = ?",
            (game_id,),
        ).fetchall()


def save_assignments(game_id, pairs):
    """Сохраняет результат жеребьёвки и помечает игру проведённой. pairs: {giver_id: receiver_id}."""
    with _session() as conn:
        conn.executemany(
            "INSERT INTO assignments (game_id, giver_id, receiver_id) VALUES (?, ?, ?)",
            [(game_id, giver, receiver) for giver, receiver in pairs.items()],
        )
        conn.execute("UPDATE games SET is_drawn = 1 WHERE id = ?", (game_id,))
