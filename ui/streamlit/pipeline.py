from __future__ import annotations

from typing import Any

_PIPELINE_STEP_LABELS = {
    "validate_input": "Валідація запиту",
    "retrieve_context": "Пошук контексту в KB",
    "researcher": "Дослідження контексту",
    "recipe_drafter": "Створення чернетки (draft)",
    "validate_draft_format": "Валідація draft",
    "ingredient_matcher": "Підбір інгредієнтів",
    "apply_ingredient_match_db": "Застосування matched інгредієнтів",
    "quality_reviewer": "Якісний review",
    "translator": "Переклад рецепта (translate)",
    "decision_node": "Фінальне рішення",
    "build_report": "Формування фінального звіту",
}

_AGENT_STAGE_KEYS = {
    "validate_input",
    "retrieve_context",
    "recipe_drafter",
    "validate_draft_format",
    "ingredient_matcher",
    "apply_ingredient_match_db",
    "quality_reviewer",
    "translator",
    "chief_editor",
    "decision_node",
    "build_report",
}


def extract_stage_key(trace_item: dict[str, Any]) -> str:
    node = str(trace_item.get("node") or "").strip()
    author = str(trace_item.get("author") or "").strip()
    label = str(trace_item.get("label") or "").strip()
    text = str(trace_item.get("text") or "").strip()

    for value in (node, author, label, text):
        if not value:
            continue
        key = value.split("/")[-1].strip().lower()
        if key in _PIPELINE_STEP_LABELS:
            return key
        if key in _AGENT_STAGE_KEYS:
            return key

    combined = " ".join(part.lower() for part in [node, author, label, text] if part)
    for candidate in _AGENT_STAGE_KEYS:
        if candidate in combined:
            return candidate

    alias_map = {
        "draft": "recipe_drafter",
        "matcher": "ingredient_matcher",
        "quality": "quality_reviewer",
        "review": "quality_reviewer",
        "translate": "translator",
        "translation": "translator",
        "editor": "chief_editor",
        "decision": "decision_node",
        "report": "build_report",
        "context": "retrieve_context",
        "validate": "validate_input",
    }
    for marker, mapped in alias_map.items():
        if marker in combined:
            return mapped
    return ""


def format_pipeline_step_name(raw_name: str) -> str:
    key = str(raw_name or "").strip()
    if not key:
        return "Крок пайплайну"
    if key in _PIPELINE_STEP_LABELS:
        return _PIPELINE_STEP_LABELS[key]
    normalized = key.replace("_", " ").strip()
    return normalized[:1].upper() + normalized[1:]


def format_pipeline_step_text(trace_item: dict[str, Any]) -> str:
    route = str(trace_item.get("route") or "").strip()
    if route:
        return f"route={route}"
    output = trace_item.get("output")
    if isinstance(output, str) and output.strip():
        compact = " ".join(output.split())
        return compact[:120]
    return ""
