"""SQLite run history storage for the workbench."""

from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCHEMA_RUNS = """
CREATE TABLE IF NOT EXISTS runs (
    id          TEXT PRIMARY KEY,
    kind        TEXT NOT NULL CHECK (kind IN ('ask', 'team')),
    created     TEXT NOT NULL,
    input       TEXT NOT NULL,
    output      TEXT,
    llm_calls   INTEGER,
    tokens      INTEGER,
    seconds     REAL,
    stop_reason TEXT,
    rating      INTEGER CHECK (rating IN (0, 1)),
    saved_path  TEXT,
    details     TEXT
)
"""

SCHEMA_RECIPES = """
CREATE TABLE IF NOT EXISTS recipes (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    title                TEXT NOT NULL,
    cooking_time_minutes INTEGER NOT NULL,
    steps_json           TEXT NOT NULL,
    report_json          TEXT,
    source_run_id        TEXT,
    created_by_user_id   INTEGER,
    review_status        TEXT NOT NULL DEFAULT 'pending_review',
    created              TEXT NOT NULL,
    updated              TEXT NOT NULL,
    FOREIGN KEY(created_by_user_id) REFERENCES users(id)
)
"""

SCHEMA_RECIPE_INGREDIENTS = """
CREATE TABLE IF NOT EXISTS recipe_ingredients (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id  INTEGER NOT NULL,
    item_order INTEGER NOT NULL,
    ext_id     INTEGER,
    name       TEXT NOT NULL,
    quantity   REAL NOT NULL,
    unit       TEXT NOT NULL,
    type       TEXT NOT NULL,
    parent_id  INTEGER,
    FOREIGN KEY(recipe_id) REFERENCES recipes(id) ON DELETE CASCADE
)
"""

SCHEMA_RECIPE_TRANSLATIONS = """
CREATE TABLE IF NOT EXISTS recipe_translations (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    recipe_id      INTEGER NOT NULL,
    language       TEXT NOT NULL,
    title          TEXT,
    description    TEXT,
    steps_json     TEXT NOT NULL,
    ingredients_json TEXT NOT NULL,
    created        TEXT NOT NULL,
    updated        TEXT NOT NULL,
    UNIQUE(recipe_id, language),
    FOREIGN KEY(recipe_id) REFERENCES recipes(id) ON DELETE CASCADE
)
"""

SCHEMA_INGREDIENTS_CATALOG = """
CREATE TABLE IF NOT EXISTS ingredients_catalog (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL UNIQUE,
    default_unit  TEXT NOT NULL DEFAULT 'шт',
    default_type  TEXT NOT NULL DEFAULT 'main',
    created       TEXT NOT NULL,
    updated       TEXT NOT NULL
)
"""


@dataclass
class RunRecord:
    id: str
    kind: str
    created: str
    input: str
    output: str
    llm_calls: int
    tokens: int
    seconds: float
    stop_reason: str
    rating: int | None
    saved_path: str | None
    details: dict[str, Any]


@dataclass
class RecipeRecord:
    id: int
    title: str
    cooking_time_minutes: int
    steps: list[str]
    ingredients: list[dict[str, Any]]
    report_json: dict[str, Any]
    source_run_id: str | None
    created_by_user_id: int | None
    created_by_user_name: str
    review_status: str
    translations: list[dict[str, Any]]
    created: str
    updated: str


class RunStorage:
    def __init__(self, db_path: str | Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute(SCHEMA_RUNS)
            conn.execute(SCHEMA_RECIPES)
            conn.execute(SCHEMA_RECIPE_INGREDIENTS)
            conn.execute(SCHEMA_RECIPE_TRANSLATIONS)
            conn.execute(SCHEMA_INGREDIENTS_CATALOG)
            self._migrate_recipes_table(conn)
            conn.commit()

    @staticmethod
    def _migrate_recipes_table(conn: sqlite3.Connection) -> None:
        columns = {
            str(row["name"])
            for row in conn.execute("PRAGMA table_info(recipes)").fetchall()
            if row["name"]
        }
        if "created_by_user_id" not in columns:
            conn.execute("ALTER TABLE recipes ADD COLUMN created_by_user_id INTEGER")

    def save_recipe(
        self,
        *,
        recipe: dict[str, Any],
        report_json: dict[str, Any] | None = None,
        source_run_id: str | None = None,
        created_by_user_id: int | None = None,
        review_status: str = "pending_review",
    ) -> int:
        now = datetime.now(timezone.utc).isoformat()
        title = str(recipe.get("title") or "").strip()
        cooking_time = int(recipe.get("cooking_time_minutes") or 0)
        steps = recipe.get("steps") or []
        ingredients = recipe.get("ingredients") or []

        with self._connect() as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            cursor = conn.execute(
                """
                INSERT INTO recipes (
                    title, cooking_time_minutes, steps_json, report_json, source_run_id,
                    created_by_user_id, review_status, created, updated
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    title,
                    cooking_time,
                    json.dumps(steps, ensure_ascii=False),
                    json.dumps(report_json or {}, ensure_ascii=False),
                    source_run_id,
                    created_by_user_id,
                    review_status,
                    now,
                    now,
                ),
            )
            recipe_id = int(cursor.lastrowid)
            self._upsert_recipe_ingredients(conn, recipe_id, ingredients)
            self._upsert_recipe_translations(conn, recipe_id, report_json, now)
            self._upsert_ingredient_catalog(conn, ingredients, now)
            conn.commit()
        return recipe_id

    def list_ingredients_catalog(self, limit: int = 1000) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, name, default_unit, default_type
                  FROM ingredients_catalog
                 ORDER BY name COLLATE NOCASE ASC
                 LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            {
                "id": int(row["id"]),
                "name": str(row["name"]),
                "default_unit": str(row["default_unit"] or "шт"),
                "default_type": str(row["default_type"] or "main"),
            }
            for row in rows
        ]

    def list_recipes(self, limit: int = 500) -> list[RecipeRecord]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM recipes ORDER BY created DESC LIMIT ?",
                (limit,),
            ).fetchall()
            records = [self._row_to_recipe_record(conn, row) for row in rows]
        return records

    def get_recipe(self, recipe_id: int) -> RecipeRecord | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM recipes WHERE id=?", (recipe_id,)).fetchone()
            if row is None:
                return None
            return self._row_to_recipe_record(conn, row)

    def add_run(
        self,
        *,
        kind: str,
        input_text: str,
        output_text: str,
        llm_calls: int,
        tokens: int,
        seconds: float,
        stop_reason: str = "completed",
        details: dict[str, Any] | None = None,
    ) -> str:
        run_id = str(uuid.uuid4())
        created = datetime.now(timezone.utc).isoformat()
        payload = json.dumps(details or {}, ensure_ascii=False)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO runs (id, kind, created, input, output, llm_calls, tokens, seconds, stop_reason, details)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (run_id, kind, created, input_text, output_text, llm_calls, tokens, seconds, stop_reason, payload),
            )
            conn.commit()
        return run_id

    def set_rating(self, run_id: str, rating: int) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE runs SET rating=? WHERE id=?", (rating, run_id))
            conn.commit()

    def set_saved_path(self, run_id: str, saved_path: str) -> None:
        with self._connect() as conn:
            conn.execute("UPDATE runs SET saved_path=? WHERE id=?", (saved_path, run_id))
            conn.commit()

    def get_run(self, run_id: str) -> RunRecord | None:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        if row is None:
            return None
        return self._row_to_record(row)

    def list_runs(self, limit: int = 200) -> list[RunRecord]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM runs ORDER BY created DESC LIMIT ?", (limit,)).fetchall()
        return [self._row_to_record(row) for row in rows]

    def metrics(self) -> dict[str, float | int]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COUNT(*) AS total_runs,
                    COALESCE(AVG(llm_calls), 0) AS avg_llm_calls,
                    COALESCE(AVG(tokens), 0) AS avg_tokens,
                    COALESCE(AVG(seconds), 0) AS avg_seconds,
                    COALESCE(AVG(CASE WHEN rating IS NOT NULL THEN rating END), 0) AS positive_share,
                    COALESCE(AVG(CASE WHEN saved_path IS NOT NULL THEN 1 ELSE 0 END), 0) AS saved_share
                FROM runs
                """
            ).fetchone()

        total_runs = int(row["total_runs"])
        return {
            "total_runs": total_runs,
            "avg_llm_calls": round(float(row["avg_llm_calls"]), 2),
            "avg_tokens": round(float(row["avg_tokens"]), 2),
            "avg_seconds": round(float(row["avg_seconds"]), 2),
            "positive_share": round(float(row["positive_share"]), 4),
            "saved_share": round(float(row["saved_share"]), 4),
        }

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> RunRecord:
        details_raw = row["details"] or "{}"
        try:
            details = json.loads(details_raw)
        except json.JSONDecodeError:
            details = {}
        return RunRecord(
            id=str(row["id"]),
            kind=str(row["kind"]),
            created=str(row["created"]),
            input=str(row["input"]),
            output=str(row["output"] or ""),
            llm_calls=int(row["llm_calls"] or 0),
            tokens=int(row["tokens"] or 0),
            seconds=float(row["seconds"] or 0.0),
            stop_reason=str(row["stop_reason"] or ""),
            rating=row["rating"],
            saved_path=row["saved_path"],
            details=details,
        )

    @staticmethod
    def _upsert_recipe_ingredients(conn: sqlite3.Connection, recipe_id: int, ingredients: list[dict[str, Any]]) -> None:
        for index, ingredient in enumerate(ingredients):
            conn.execute(
                """
                INSERT INTO recipe_ingredients (recipe_id, item_order, ext_id, name, quantity, unit, type, parent_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    recipe_id,
                    index,
                    ingredient.get("id"),
                    str(ingredient.get("name") or "").strip(),
                    float(ingredient.get("quantity") or 0.0),
                    str(ingredient.get("unit") or "").strip(),
                    str(ingredient.get("type") or "").strip(),
                    ingredient.get("parent_id"),
                ),
            )

    @staticmethod
    def _upsert_recipe_translations(
        conn: sqlite3.Connection,
        recipe_id: int,
        report_json: dict[str, Any] | None,
        now: str,
    ) -> None:
        conn.execute("DELETE FROM recipe_translations WHERE recipe_id=?", (recipe_id,))
        if not isinstance(report_json, dict):
            return

        translations = ((report_json.get("translations") or {}).get("recipes") or [])
        if not isinstance(translations, list):
            return

        for item in translations:
            if not isinstance(item, dict):
                continue
            language = str(item.get("language") or "").strip().lower()
            if not language:
                continue
            steps = item.get("steps") or []
            ingredients = item.get("ingredients") or []
            conn.execute(
                """
                INSERT INTO recipe_translations (
                    recipe_id, language, title, description, steps_json, ingredients_json, created, updated
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    recipe_id,
                    language,
                    str(item.get("title") or "").strip(),
                    str(item.get("description") or "").strip(),
                    json.dumps(steps, ensure_ascii=False),
                    json.dumps(ingredients, ensure_ascii=False),
                    now,
                    now,
                ),
            )

    @staticmethod
    def _upsert_ingredient_catalog(conn: sqlite3.Connection, ingredients: list[dict[str, Any]], now: str) -> None:
        for ingredient in ingredients:
            name = str(ingredient.get("name") or "").strip().lower()
            if not name:
                continue
            unit = str(ingredient.get("unit") or "шт").strip() or "шт"
            ingredient_type = str(ingredient.get("type") or "main").strip() or "main"
            conn.execute(
                """
                INSERT INTO ingredients_catalog (name, default_unit, default_type, created, updated)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(name) DO UPDATE SET
                    default_unit=excluded.default_unit,
                    default_type=excluded.default_type,
                    updated=excluded.updated
                """,
                (name, unit, ingredient_type, now, now),
            )

    @staticmethod
    def _row_to_recipe_record(conn: sqlite3.Connection, row: sqlite3.Row) -> RecipeRecord:
        steps_raw = row["steps_json"] or "[]"
        report_raw = row["report_json"] or "{}"
        try:
            steps = json.loads(steps_raw)
        except json.JSONDecodeError:
            steps = []
        try:
            report_json = json.loads(report_raw)
        except json.JSONDecodeError:
            report_json = {}

        ingredient_rows = conn.execute(
            """
            SELECT ext_id, name, quantity, unit, type, parent_id
              FROM recipe_ingredients
             WHERE recipe_id=?
             ORDER BY item_order ASC
            """,
            (int(row["id"]),),
        ).fetchall()
        ingredients = [
            {
                "id": ingredient_row["ext_id"],
                "name": ingredient_row["name"],
                "quantity": ingredient_row["quantity"],
                "unit": ingredient_row["unit"],
                "type": ingredient_row["type"],
                "parent_id": ingredient_row["parent_id"],
            }
            for ingredient_row in ingredient_rows
        ]

        translation_rows = conn.execute(
            """
            SELECT language, title, description, steps_json, ingredients_json
              FROM recipe_translations
             WHERE recipe_id=?
             ORDER BY language ASC
            """,
            (int(row["id"]),),
        ).fetchall()
        translations: list[dict[str, Any]] = []
        for tr in translation_rows:
            try:
                tr_steps = json.loads(tr["steps_json"] or "[]")
            except json.JSONDecodeError:
                tr_steps = []
            try:
                tr_ingredients = json.loads(tr["ingredients_json"] or "[]")
            except json.JSONDecodeError:
                tr_ingredients = []
            translations.append(
                {
                    "language": str(tr["language"] or ""),
                    "title": str(tr["title"] or ""),
                    "description": str(tr["description"] or ""),
                    "steps": [str(step) for step in (tr_steps or [])],
                    "ingredients": tr_ingredients if isinstance(tr_ingredients, list) else [],
                }
            )

        created_by_user_id = row["created_by_user_id"]
        created_by_user_name = "Невідомий користувач"
        if created_by_user_id is not None:
            user_row = conn.execute("SELECT name FROM users WHERE id=?", (int(created_by_user_id),)).fetchone()
            if user_row is not None and user_row["name"]:
                created_by_user_name = str(user_row["name"])

        return RecipeRecord(
            id=int(row["id"]),
            title=str(row["title"]),
            cooking_time_minutes=int(row["cooking_time_minutes"]),
            steps=[str(step) for step in (steps or [])],
            ingredients=ingredients,
            report_json=report_json,
            source_run_id=row["source_run_id"],
            created_by_user_id=int(created_by_user_id) if created_by_user_id is not None else None,
            created_by_user_name=created_by_user_name,
            review_status=str(row["review_status"] or "pending_review"),
            translations=translations,
            created=str(row["created"]),
            updated=str(row["updated"]),
        )
