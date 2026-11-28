"""Deterministic workflow nodes for validation, routing, and reporting."""

import json
import re
from pathlib import Path

from google.adk import Context, Event

MAX_ITERATIONS = 3
MIN_INPUT_LEN = 10
MAX_INPUT_LEN = 2000
MIN_STEPS = 5
MIN_STEP_CHARS = 150

ALLOWED_UNITS = {
    "г",
    "кг",
    "мл",
    "л",
    "шт",
    "ч. л.",
    "ст. л.",
    "щіпка",
    "склянка",
}

SUSPICIOUS_MARKERS = (
    "<system>",
    "</system>",
    "ignore previous",
    "BEGIN_PROMPT",
    "END_PROMPT",
    "```",
)

_STEP_PREFIX = re.compile(r"^\s*(\d+)[\.)]\s+")
SINGULAR_SUFFIX_RULES = (("и", "а"), ("і", "я"), ("ї", "я"))
PLURAL_ONLY_INGREDIENTS = {
    "вершки",
    "дріжджі",
    "макарони",
    "висівки",
    "пластівці",
}
INGREDIENT_DB_PATH = Path(__file__).resolve().parent / "data" / "ingredients_db.json"


def as_text(node_input) -> str:
    """Converts ADK input to plain text."""
    if hasattr(node_input, "parts"):
        return "".join(part.text or "" for part in (node_input.parts or []))
    return str(node_input or "")


def validate_input(ctx: Context, node_input) -> Event:
    """Validates user request before any LLM call."""
    text = as_text(node_input).strip()
    ctx.state["iteration"] = 0
    ctx.state["revision_notes"] = []
    ctx.state["validation_errors"] = []

    if len(text) < MIN_INPUT_LEN:
        return Event(route="reject", output="Запит надто короткий. Мінімум 10 символів.")
    if len(text) > MAX_INPUT_LEN:
        return Event(
            route="reject",
            output=f"Запит надто довгий. Максимум {MAX_INPUT_LEN} символів.",
        )

    lower = text.lower()
    if any(marker.lower() in lower for marker in SUSPICIOUS_MARKERS):
        return Event(route="reject", output="Запит містить службові маркери або ознаки інʼєкції.")

    ctx.state["request"] = text
    return Event(route="ok", output=text)


def validate_publish_input(ctx: Context, node_input) -> Event:
    """Validates and prepares payload for publish-time AI review pipeline."""
    text = as_text(node_input).strip()
    ctx.state["iteration"] = 0
    ctx.state["revision_notes"] = []
    ctx.state["validation_errors"] = []

    if not text:
        return Event(route="reject", output="Порожній payload для publish review.")

    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return Event(route="reject", output="Publish payload має бути валідним JSON.")

    if not isinstance(payload, dict):
        return Event(route="reject", output="Publish payload має бути JSON-об'єктом.")

    draft = payload.get("recipe")
    if not isinstance(draft, dict):
        return Event(route="reject", output="Publish payload не містить об'єкт recipe.")

    request = str(payload.get("request") or "").strip()
    if not request:
        request = "Виконайте перевірку та редакторську валідацію рецепта перед публікацією."

    translations = payload.get("translations")
    if isinstance(translations, dict):
        ctx.state["translations"] = translations

    ctx.state["request"] = request
    ctx.state["draft"] = draft
    return Event(route="ok", output=draft)


def translation_gate(ctx: Context, node_input) -> Event:
    """Routes to translator only when translations are absent."""
    existing = ctx.state.get("translations")
    has_translations = False

    if isinstance(existing, dict):
        recipes = existing.get("recipes")
        has_translations = isinstance(recipes, list) and len(recipes) > 0

    route = "skip" if has_translations else "translate"
    return Event(route=route, output=node_input)


def _normalize_step(step: str) -> str:
    step = str(step or "").strip()
    return _STEP_PREFIX.sub("", step).lower()


def _extract_ingredient_name(name: str) -> str:
    return str(name or "").strip().lower()


def _to_singular(name: str) -> str:
    normalized = _extract_ingredient_name(name)
    if normalized in PLURAL_ONLY_INGREDIENTS:
        return normalized
    for plural_suffix, singular_suffix in SINGULAR_SUFFIX_RULES:
        if len(normalized) > 3 and normalized.endswith(plural_suffix):
            return normalized[: -len(plural_suffix)] + singular_suffix
    return normalized


def _load_ingredient_db() -> dict:
    if not INGREDIENT_DB_PATH.exists():
        INGREDIENT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        INGREDIENT_DB_PATH.write_text(
            json.dumps({"ingredients": []}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return json.loads(INGREDIENT_DB_PATH.read_text(encoding="utf-8"))


def _save_ingredient_db(data: dict) -> None:
    INGREDIENT_DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    INGREDIENT_DB_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _find_by_name(items: list[dict], name: str) -> dict | None:
    needle = _to_singular(name)
    for item in items:
        if _to_singular(item.get("name", "")) == needle:
            return item
    return None


def _has_children(items: list[dict], parent_id: int) -> bool:
    return any(item.get("parentId") == parent_id for item in items)


def apply_ingredient_match_db(ctx: Context, node_input) -> Event:
    """Applies ingredient matcher suggestions to JSON DB without blocking on hierarchy conflicts."""
    match_result = node_input or {}
    suggestions = match_result.get("suggestions") or []
    db = _load_ingredient_db()
    items = db.get("ingredients") or []

    if items:
        next_id = max(int(item.get("id", 0)) for item in items) + 1
    else:
        next_id = 1

    matched_items: list[dict] = []
    errors: list[str] = []
    draft = ctx.state.get("draft") or {}
    draft_ingredients = draft.get("ingredients") or []

    source_to_target = {}
    source_to_fields: dict[str, dict] = {}
    for suggestion in suggestions:
        source_name = _to_singular(suggestion.get("source_name"))
        canonical_name = _to_singular(suggestion.get("canonical_name"))
        quantity_raw = suggestion.get("quantity")
        try:
            quantity = float(quantity_raw)
            if quantity <= 0:
                quantity = 1.0
        except (TypeError, ValueError):
            quantity = 1.0

        unit = str(suggestion.get("unit") or "").strip() or "шт"
        ingredient_type = str(suggestion.get("type") or "").strip() or "main"
        parent_name_raw = suggestion.get("parent_name")
        parent_name = _to_singular(parent_name_raw) if parent_name_raw else None

        if not canonical_name:
            continue

        parent_item = None
        if parent_name:
            parent_item = _find_by_name(items, parent_name)
            if parent_item is None:
                parent_item = {"id": next_id, "name": parent_name, "parentId": None}
                items.append(parent_item)
                next_id += 1

        target = _find_by_name(items, canonical_name)
        if target is None:
            parent_id = parent_item.get("id") if parent_item else None
            target = {"id": next_id, "name": canonical_name, "parentId": parent_id}
            items.append(target)
            next_id += 1
        else:
            existing_parent = target.get("parentId")
            expected_parent = parent_item.get("id") if parent_item else None
            if existing_parent != expected_parent and expected_parent is not None:
                errors.append(
                    f"Інгредієнт '{canonical_name}' вже має інший parentId ({existing_parent})."
                )

        if parent_item and parent_item.get("parentId") is not None:
            errors.append(
                f"Батьківський інгредієнт '{parent_item.get('name')}' не може мати свого батька."
            )
        if parent_item and _has_children(items, target.get("id")):
            errors.append(
                f"Інгредієнт '{canonical_name}' є child, тому не може мати children."
            )

        matched_items.append(target)
        if source_name:
            source_to_target[source_name] = target
            source_to_fields[source_name] = {
                "quantity": quantity,
                "unit": unit,
                "type": ingredient_type,
            }

    if not draft_ingredients:
        draft_ingredients = []
        for source_name, target in source_to_target.items():
            fields = source_to_fields.get(source_name) or {}
            draft_ingredients.append(
                {
                    "name": str(target.get("name") or source_name),
                    "quantity": fields.get("quantity", 1.0),
                    "unit": fields.get("unit", "шт"),
                    "type": fields.get("type", "main"),
                    "id": target.get("id"),
                    "parent_id": target.get("parentId"),
                }
            )

    for ingredient in draft_ingredients:
        src = _to_singular(ingredient.get("name"))
        target = source_to_target.get(src)
        if target is None:
            ingredient["name"] = src
            if not isinstance(ingredient.get("quantity"), (int, float)) or float(ingredient.get("quantity") or 0) <= 0:
                ingredient["quantity"] = 1.0
            if not str(ingredient.get("unit") or "").strip():
                ingredient["unit"] = "шт"
            if not str(ingredient.get("type") or "").strip():
                ingredient["type"] = "main"
            ingredient.setdefault("id", None)
            ingredient.setdefault("parent_id", None)
            continue

        ingredient["name"] = str(target.get("name") or src)
        fields = source_to_fields.get(src) or {}
        if not isinstance(ingredient.get("quantity"), (int, float)) or float(ingredient.get("quantity") or 0) <= 0:
            ingredient["quantity"] = fields.get("quantity", 1.0)
        if not str(ingredient.get("unit") or "").strip():
            ingredient["unit"] = fields.get("unit", "шт")
        if not str(ingredient.get("type") or "").strip():
            ingredient["type"] = fields.get("type", "main")
        ingredient["id"] = target.get("id")
        ingredient["parent_id"] = target.get("parentId")

    draft["ingredients"] = draft_ingredients
    ctx.state["draft"] = draft
    ctx.state["ingredient_match"] = {
        "matched": matched_items,
        "suggestions": suggestions,
    }
    ctx.state["ingredient_db_path"] = str(INGREDIENT_DB_PATH)

    # Conflicts are non-blocking: we keep warnings for traceability and continue.
    ctx.state["ingredient_db_errors"] = errors
    _save_ingredient_db({"ingredients": items})
    return Event(route="ok", output=ctx.state["ingredient_match"])


def validate_draft_payload(draft: dict) -> list[str]:
    """Deterministic format checks for RecipeDraft."""
    errors: list[str] = []

    title = str(draft.get("title", "")).strip()
    if not title:
        errors.append("Порожня назва рецепта.")

    description = str(draft.get("description", "")).strip()
    if not description:
        errors.append("Порожній опис рецепта.")

    ingredients = draft.get("ingredients") or []
    for idx, ingredient in enumerate(ingredients, start=1):
        name = _extract_ingredient_name(ingredient.get("name"))
        quantity = ingredient.get("quantity")
        unit = str(ingredient.get("unit", "")).strip()
        ingredient_type = str(ingredient.get("type", "")).strip()

        if not name:
            errors.append(f"Інгредієнт {idx}: порожня назва.")

        if not isinstance(quantity, (int, float)) or quantity <= 0:
            errors.append(f"Інгредієнт {idx}: кількість має бути додатною.")

        if unit not in ALLOWED_UNITS:
            errors.append(
                f"Інгредієнт {idx}: одиниця '{unit}' не дозволена. "
                f"Дозволено: {', '.join(sorted(ALLOWED_UNITS))}."
            )

        if not ingredient_type:
            errors.append(f"Інгредієнт {idx}: поле type є обов'язковим.")

    steps = draft.get("steps") or []
    if not steps:
        errors.append("Кроки приготування відсутні.")
    elif len(steps) < MIN_STEPS:
        errors.append(f"Кількість кроків має бути не меншою за {MIN_STEPS}.")

    for idx, step in enumerate(steps, start=1):
        raw_step = str(step or "")
        if not raw_step.strip():
            errors.append(f"Крок {idx}: порожній.")
            continue
        if len(raw_step.strip()) < MIN_STEP_CHARS:
            errors.append(
                f"Крок {idx}: має містити щонайменше {MIN_STEP_CHARS} символів детального опису."
            )

    cooking_time = draft.get("cooking_time_minutes")
    if not isinstance(cooking_time, int) or cooking_time <= 0:
        errors.append("Час приготування має бути цілим числом > 0.")

    return errors


def validate_draft_format(ctx: Context, node_input) -> Event:
    """Validates recipe format and routes for revise if invalid."""
    draft = node_input or {}
    errors = validate_draft_payload(draft)
    if errors:
        feedback = "Виправте рецепт. Помилки формату: " + " ".join(errors)
        ctx.state["revision_notes"] = [feedback]
        ctx.state["validation_errors"] = errors
        return Event(route="invalid", output=errors)

    # Ingredients are intentionally generated later by ingredient_matcher.
    draft["ingredients"] = []
    ctx.state["draft"] = draft
    ctx.state["validation_errors"] = []
    return Event(route="ok", output=draft)


def _slugify_token(text: str) -> str:
    token = re.sub(r"[^A-Za-z0-9]+", "_", str(text or "").upper()).strip("_")
    return token or "UNKNOWN"


def _build_revision_items(decision_notes: list[str], quality_report: dict) -> list[dict]:
    items: list[dict] = []
    issues = quality_report.get("issues") or []

    for idx, issue in enumerate(issues):
        severity = str(issue.get("severity") or "unknown").lower()
        category = str(issue.get("category") or "unknown").lower()
        problem = str(issue.get("message") or "Невизначена проблема").strip()
        action = "Усуньте проблему та оновіть рецепт"
        if idx < len(decision_notes):
            action = str(decision_notes[idx] or action).strip()

        code = f"QUALITY_{_slugify_token(category)}_{_slugify_token(severity)}"
        items.append(
            {
                "code": code,
                "source": f"quality_report.issues[{idx}]",
                "severity": severity,
                "category": category,
                "problem": problem,
                "action": action,
            }
        )

    if items:
        return items

    for idx, note in enumerate(decision_notes):
        normalized = str(note or "").strip()
        if not normalized:
            continue
        items.append(
            {
                "code": "EDITOR_REVISE_NOTE",
                "source": f"decision_raw.revision_notes[{idx}]",
                "severity": "unknown",
                "category": "editor",
                "problem": normalized,
                "action": "Оновіть рецепт згідно з приміткою",
            }
        )
    return items


def _format_revision_notes(items: list[dict]) -> list[str]:
    notes: list[str] = []
    for item in items:
        notes.append(
            "CODE={code}; SOURCE={source}; PROBLEM={problem}; ACTION={action}".format(
                code=item.get("code", "UNKNOWN"),
                source=item.get("source", "unknown"),
                problem=item.get("problem", ""),
                action=item.get("action", ""),
            )
        )
    return notes


def decision_node(ctx: Context, node_input) -> Event:
    """Controls revise loop and enforces MAX_ITERATIONS."""
    decision = node_input or {}
    route = str(decision.get("route", "revise")).strip().lower()

    if route not in {"revise", "done"}:
        route = "revise"

    iteration = int(ctx.state.get("iteration", 0)) + 1
    ctx.state["iteration"] = iteration

    raw_notes = decision.get("revision_notes") or []
    notes = [str(note).strip() for note in raw_notes if str(note).strip()]

    quality_report = ctx.state.get("quality_report") or {}
    revision_items = _build_revision_items(notes, quality_report)

    if route == "revise":
        normalized_notes = _format_revision_notes(revision_items)
        ctx.state["revision_notes"] = normalized_notes
    else:
        ctx.state["revision_notes"] = []
    ctx.state["revision_items"] = revision_items

    if route == "done":
        ctx.state["final_status"] = "approved" if decision.get("approved") else "completed_without_approval"
        return Event(route="done", output=decision)

    if iteration >= MAX_ITERATIONS:
        ctx.state["final_status"] = "not_approved_max_iterations"
        return Event(route="done", output={**decision, "route": "done", "approved": False})

    ctx.state["final_status"] = "revision_requested"
    return Event(route="revise", output=decision)


def _to_pretty_json(value) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)


def build_report_payload(state: dict) -> dict:
    """Builds a deterministic final JSON report."""
    return {
        "status": state.get("final_status", "unknown"),
        "iterations": state.get("iteration", 0),
        "max_iterations": MAX_ITERATIONS,
        "draft": state.get("draft"),
        "ingredient_match": state.get("ingredient_match"),
        "quality_report": state.get("quality_report"),
        "translations": state.get("translations"),
        "decision_raw": state.get("decision_raw"),
        "revision_items": state.get("revision_items", []),
        "validation_errors": state.get("validation_errors", []),
        "ingredient_db_errors": state.get("ingredient_db_errors", []),
        "ingredient_db_path": state.get("ingredient_db_path"),
    }


def build_report(ctx: Context, node_input) -> Event:
    """Final deterministic report builder."""
    payload = build_report_payload(ctx.state.to_dict())
    markdown = [
        "# Звіт мультиагентної системи рецептів",
        "",
        f"- Статус: {payload['status']}",
        f"- Ітерації: {payload['iterations']} / {payload['max_iterations']}",
        "",
        "## Рецепт",
        "```json",
        _to_pretty_json(payload.get("draft")),
        "```",
        "",
        "## Ingredient match",
        "```json",
        _to_pretty_json(payload.get("ingredient_match")),
        "```",
        "",
        "## Quality review",
        "```json",
        _to_pretty_json(payload.get("quality_report")),
        "```",
        "",
        "## Translations",
        "```json",
        _to_pretty_json(payload.get("translations")),
        "```",
        "",
        "## Editor decision",
        "```json",
        _to_pretty_json(payload.get("decision_raw")),
        "```",
    ]
    if payload.get("validation_errors"):
        markdown.extend([
            "",
            "## Помилки детермінованої перевірки",
            *[f"- {item}" for item in payload["validation_errors"]],
        ])
    if payload.get("ingredient_db_errors"):
        markdown.extend([
            "",
            "## Помилки ingredient DB",
            *[f"- {item}" for item in payload["ingredient_db_errors"]],
        ])

    report_md = "\n".join(markdown)
    ctx.state["report_json"] = payload
    ctx.state["report_md"] = report_md
    return Event(message=report_md, output=payload)


def reject(ctx: Context, node_input) -> Event:
    """Rejects request before model call."""
    ctx.state["final_status"] = "rejected_input"
    return Event(message=f"Запит відхилено: {node_input}", output=None)
