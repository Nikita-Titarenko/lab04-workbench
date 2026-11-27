"""Authentication storage and helpers backed by the same SQLite database."""

from __future__ import annotations

import hashlib
import hmac
import os
import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

SCHEMA_USERS = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    password_salt TEXT NOT NULL,
    name          TEXT NOT NULL,
    is_admin      INTEGER NOT NULL DEFAULT 0,
    created       TEXT NOT NULL,
    updated       TEXT NOT NULL
)
"""

DEFAULT_ADMIN_EMAIL = "nikitatitarenko81@gmail.com"
DEFAULT_ADMIN_PASSWORD = "77228Glnik"
DEFAULT_ADMIN_NAME = "Seed Admin"


@dataclass
class UserRecord:
    id: int
    email: str
    name: str
    is_admin: bool
    created: str
    updated: str


class AuthStorage:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()
        self.ensure_seed_admin()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(SCHEMA_USERS)
            conn.commit()

    @staticmethod
    def _hash_password(password: str, salt: bytes) -> str:
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
        return digest.hex()

    def ensure_seed_admin(self) -> None:
        email = DEFAULT_ADMIN_EMAIL.strip().lower()
        now = datetime.now(UTC).isoformat()

        with self._connect() as conn:
            row = conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()
            salt = os.urandom(16)
            password_hash = self._hash_password(DEFAULT_ADMIN_PASSWORD, salt)
            if row is None:
                conn.execute(
                    """
                    INSERT INTO users (email, password_hash, password_salt, name, is_admin, created, updated)
                    VALUES (?, ?, ?, ?, 1, ?, ?)
                    """,
                    (email, password_hash, salt.hex(), DEFAULT_ADMIN_NAME, now, now),
                )
            else:
                conn.execute(
                    """
                    UPDATE users
                       SET is_admin=1, password_hash=?, password_salt=?, name=?, updated=?
                     WHERE email=?
                    """,
                    (password_hash, salt.hex(), DEFAULT_ADMIN_NAME, now, email),
                )
            conn.commit()

    def register_user(self, *, email: str, password: str, name: str) -> UserRecord:
        normalized_email = email.strip().lower()
        display_name = name.strip()
        if not normalized_email:
            raise ValueError("Email is required.")
        if not password:
            raise ValueError("Password is required.")
        if not display_name:
            raise ValueError("Name is required.")

        now = datetime.now(UTC).isoformat()
        salt = os.urandom(16)
        password_hash = self._hash_password(password, salt)
        is_admin = 1 if normalized_email == DEFAULT_ADMIN_EMAIL else 0

        try:
            with self._connect() as conn:
                cursor = conn.execute(
                    """
                    INSERT INTO users (email, password_hash, password_salt, name, is_admin, created, updated)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (normalized_email, password_hash, salt.hex(), display_name, is_admin, now, now),
                )
                user_id = int(cursor.lastrowid)
                conn.commit()
        except sqlite3.IntegrityError as exc:
            raise ValueError("User with this email already exists.") from exc

        return UserRecord(
            id=user_id,
            email=normalized_email,
            name=display_name,
            is_admin=bool(is_admin),
            created=now,
            updated=now,
        )

    def authenticate_user(self, *, email: str, password: str) -> UserRecord | None:
        normalized_email = email.strip().lower()
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE email=?", (normalized_email,)).fetchone()

        if row is None:
            return None

        salt_hex = str(row["password_salt"])
        expected_hash = str(row["password_hash"])
        computed = self._hash_password(password, bytes.fromhex(salt_hex))
        if not hmac.compare_digest(expected_hash, computed):
            return None

        return UserRecord(
            id=int(row["id"]),
            email=str(row["email"]),
            name=str(row["name"]),
            is_admin=bool(int(row["is_admin"])),
            created=str(row["created"]),
            updated=str(row["updated"]),
        )

    def get_user_by_id(self, user_id: int) -> UserRecord | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id=?", (user_id,)).fetchone()

        if row is None:
            return None

        return UserRecord(
            id=int(row["id"]),
            email=str(row["email"]),
            name=str(row["name"]),
            is_admin=bool(int(row["is_admin"])),
            created=str(row["created"]),
            updated=str(row["updated"]),
        )
