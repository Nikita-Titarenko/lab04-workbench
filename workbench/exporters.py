"""Recipe exporters and vault saving helpers."""

from __future__ import annotations

import csv
import io
import json
import re
from datetime import datetime
from pathlib import Path
from typing import Any


def build_recipe_export_payload(report_json: dict[str, Any]) -> dict[str, Any]:
    draft = report_json.get("draft") or {}
    translations = (report_json.get("translations") or {}).get("recipes") or []
    return {
        "status": report_json.get("status"),
        "iterations": report_json.get("iterations"),
        "recipe": draft,
        "translations": translations,
    }


def export_recipe_json_bytes(report_json: dict[str, Any]) -> bytes:
    payload = build_recipe_export_payload(report_json)
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def export_ingredients_csv_bytes(report_json: dict[str, Any]) -> bytes:
    draft = report_json.get("draft") or {}
    translations = (report_json.get("translations") or {}).get("recipes") or []
    ingredients = list(draft.get("ingredients") or [])

    translated_index: dict[str, dict[str, str]] = {}
    for tr in translations:
        lang = str(tr.get("language") or "").strip()
        for ing in tr.get("ingredients") or []:
            key = _ingredient_key(ing)
            translated_index.setdefault(key, {})[lang] = str(ing.get("name") or "")

    stream = io.StringIO()
    writer = csv.DictWriter(
        stream,
        fieldnames=[
            "id",
            "parentId",
            "name_uk",
            "quantity",
            "unit",
            "type",
            "name_en",
            "name_pl",
            "name_de",
            "status",
        ],
    )
    writer.writeheader()
    for ing in ingredients:
        key = _ingredient_key(ing)
        tr = translated_index.get(key, {})
        writer.writerow(
            {
                "id": ing.get("id"),
                "parentId": ing.get("parent_id"),
                "name_uk": ing.get("name"),
                "quantity": ing.get("quantity"),
                "unit": ing.get("unit"),
                "type": ing.get("type"),
                "name_en": tr.get("en", ""),
                "name_pl": tr.get("pl", ""),
                "name_de": tr.get("de", ""),
                "status": "found_in_db" if ing.get("id") is not None else "created_new",
            }
        )

    return stream.getvalue().encode("utf-8")


def save_to_vault(vault_path: Path, title: str, body_markdown: str) -> Path:
    inbox = vault_path / "Inbox"
    inbox.mkdir(parents=True, exist_ok=True)

    base = _safe_slug(title)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    file_path = inbox / f"{stamp}-{base}.md"

    suffix = 1
    while file_path.exists():
        file_path = inbox / f"{stamp}-{base}-{suffix}.md"
        suffix += 1

    content = f"# {title}\n\n{body_markdown.strip()}\n"
    file_path.write_text(content, encoding="utf-8")
    return file_path


def save_team_trace_bundle(
    trace_root: Path,
    *,
    run_id: str,
    request: str,
    report_md: str,
    report_json: dict[str, Any],
    kb_context: str,
    trace: list[dict[str, Any]],
    llm_trace: list[dict[str, Any]],
) -> Path:
    run_dir = trace_root / run_id
    steps_dir = run_dir / "steps"
    steps_dir.mkdir(parents=True, exist_ok=True)

    summary_payload = {
        "run_id": run_id,
        "trace_events": len(trace),
        "llm_events": len(llm_trace),
    }
    (run_dir / "summary.json").write_text(
        json.dumps(summary_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    (run_dir / "request.txt").write_text(request.strip() + "\n", encoding="utf-8")
    (run_dir / "report.md").write_text(report_md or "", encoding="utf-8")
    (run_dir / "report.json").write_text(
        json.dumps(report_json or {}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (run_dir / "kb_context.txt").write_text(kb_context or "", encoding="utf-8")
    (run_dir / "trace.json").write_text(
        json.dumps(trace, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (run_dir / "llm_trace.json").write_text(
        json.dumps(llm_trace, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    sequence_lines: list[str] = [
        f"# Team Trace: {run_id}",
        "",
        f"- Подій trace: {len(trace)}",
        f"- Подій llm_trace: {len(llm_trace)}",
        "",
        "## Послідовність кроків",
        "",
    ]

    for index, event in enumerate(trace, start=1):
        label = str(event.get("label") or event.get("node") or event.get("author") or "step")
        text = str(event.get("text") or "").strip()
        t_value = event.get("t")
        author = str(event.get("author") or "")
        node = str(event.get("node") or "")
        kind = str(event.get("kind") or "")

        step_slug = _safe_slug(label)[:40] or "step"
        step_name = f"{index:03d}-{step_slug}.json"
        step_payload = {
            "index": index,
            "sequence_label": label,
            "event": event,
        }
        (steps_dir / step_name).write_text(
            json.dumps(step_payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        sequence_lines.append(
            f"{index}. [{kind or 'event'}] {label} (t={t_value}s, author={author or '-'}, node={node or '-'})"
        )
        if text:
            sequence_lines.append(f"   - result: {text}")
        sequence_lines.append(f"   - file: steps/{step_name}")

    (run_dir / "sequence.md").write_text("\n".join(sequence_lines).strip() + "\n", encoding="utf-8")
    return run_dir


def _safe_slug(text: str) -> str:
    value = re.sub(r"\s+", "-", text.strip().lower())
    value = re.sub(r"[^a-z0-9а-яіїєґ\-]+", "", value)
    value = value.strip("-")
    return value or "recipe"


def _ingredient_key(ingredient: dict[str, Any]) -> str:
    return "|".join(
        [
            str(ingredient.get("name") or "").strip().lower(),
            str(ingredient.get("quantity") or ""),
            str(ingredient.get("unit") or "").strip().lower(),
        ]
    )
