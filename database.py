"""SQLite storage for the master password hash and login-attempt state."""

import sqlite3
from contextlib import closing

import storage


DATABASE_PATH = storage.DATA_DIR / "appguard.db"

# Remembers which database file has already been set up, so every public
# function can be called safely without calling create_database() first.
_ready_path = None


def connect_db():
    return sqlite3.connect(DATABASE_PATH)


def create_database():
    """Create the tables if they do not exist yet."""

    global _ready_path

    with closing(connect_db()) as connection, connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                password_hash TEXT NOT NULL
            )
        """)

        # Single-row table that remembers failed logins even after
        # the program is closed and reopened.
        connection.execute("""
            CREATE TABLE IF NOT EXISTS login_attempts (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                failed_count INTEGER NOT NULL DEFAULT 0,
                locked_until REAL NOT NULL DEFAULT 0
            )
        """)

        connection.execute(
            "INSERT OR IGNORE INTO login_attempts (id) VALUES (1)"
        )

    _ready_path = DATABASE_PATH


def _ensure_ready():

    if _ready_path != DATABASE_PATH:
        create_database()


def save_password(password_hash):
    """Store the master password hash, replacing any previous one."""

    _ensure_ready()

    with closing(connect_db()) as connection, connection:

        connection.execute("DELETE FROM users")

        connection.execute(
            "INSERT INTO users (password_hash) VALUES (?)",
            (password_hash,)
        )

        connection.execute(
            "UPDATE login_attempts "
            "SET failed_count = 0, locked_until = 0 WHERE id = 1"
        )


def get_password_hash():
    """Return the stored hash, or None if no password was created yet."""

    _ensure_ready()

    with closing(connect_db()) as connection:

        row = connection.execute(
            "SELECT password_hash FROM users ORDER BY id DESC LIMIT 1"
        ).fetchone()

    return row[0] if row else None


def get_login_state():
    """Return (failed_count, locked_until_timestamp)."""

    _ensure_ready()

    with closing(connect_db()) as connection:

        row = connection.execute(
            "SELECT failed_count, locked_until "
            "FROM login_attempts WHERE id = 1"
        ).fetchone()

    return (row[0], row[1]) if row else (0, 0.0)


def set_login_state(failed_count, locked_until):

    _ensure_ready()

    with closing(connect_db()) as connection, connection:

        connection.execute(
            "UPDATE login_attempts "
            "SET failed_count = ?, locked_until = ? WHERE id = 1",
            (failed_count, locked_until)
        )
