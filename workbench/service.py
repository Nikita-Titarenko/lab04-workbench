"""Service layer for workbench use-cases."""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

import requests

from app.env import load_env_file
from app.nodes import MIN_STEP_CHARS, MIN_STEPS, validate_draft_payload
from workbench.exporters import save_team_trace_bundle, save_to_vault
from workbench.runner import RunResult, run_agent
from workbench.storage import RecipeRecord, RunRecord, RunStorage

SOURCE_RE = re.compile(r"\[\[([^\]]+)\]\]")


@dataclass
class AskResult:
    run_id: str
    answer: str
    sources: list[str]


@dataclass
class TeamResult:
    run_id: str
    report_json: dict[str, Any]
    report_md: str
    trace: list[dict[str, Any]]
    llm_trace: list[dict[str, Any]]
    kb_context: str


@dataclass
class RecipeReviewResult:
    recipe: dict[str, Any]
    issues: list[str]
    auto_fixed: bool
    review_status: str


class WorkbenchService:
    def __init__(
        self,
        *,
        model: Any,
        storage: RunStorage,
        vault_path: Path,
        kb_tools: Any | None = None,
        runner_fn: Callable[[Any, str, Any | None], RunResult] = run_agent,
        kb_search_fn: Callable[[str], str] | None = None,
        kb_agent: Any | None = None,
        team_agent: Any | None = None,
        publish_review_agent: Any | None = None,
    ):
        self.model = model
        self.storage = storage
        self.vault_path = vault_path
        self.runner_fn = runner_fn
        self.kb_tools = kb_tools
        self.trace_dir = self._resolve_trace_dir()

        self.kb_search_fn = kb_search_fn or self._default_kb_search(kb_tools)
        self.kb_agent = kb_agent if kb_agent is not None else self._build_default_kb_agent(model, kb_tools)
        self.team_agent = team_agent if team_agent is not None else self._build_default_team_agent(model)
        self.publish_review_agent = (
            publish_review_agent
            if publish_review_agent is not None
            else self._build_default_publish_review_agent(model)
        )

    def sync_kb_index(self) -> bool:
        """Indexes current vault into Chroma if KB tools are available."""
        if self.kb_tools is None:
            return False

        store = getattr(self.kb_tools, "store", None)
        vault = getattr(self.kb_tools, "vault", None)
        if store is None or vault is None:
            return False

        try:
            from kb.indexer import index_vault

            chunk_chars = int(os.getenv("KB_CHUNK_CHARS", "400"))
            index_vault(Path(vault), store, max_chars=chunk_chars)
            return True
        except Exception:
            return False

    @staticmethod
    def _resolve_trace_dir() -> Path:
        configured = os.getenv("WORKBENCH_TRACE_DIR", "artifacts/team_traces")
        path = Path(configured).expanduser().resolve()
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _default_kb_search(self, kb_tools: Any | None) -> Callable[[str], str]:
        if kb_tools is not None:
            return kb_tools.search_knowledge

        try:
            from app.knowledge import search_knowledge

            return search_knowledge
        except Exception:
            return lambda query: "NOT_FOUND: no knowledge base"

    def _build_default_kb_agent(self, model: Any, kb_tools: Any | None) -> Any | None:
        if kb_tools is None:
            return None
        from app.kb_assistant import build_kb_assistant

        return build_kb_assistant(model, kb_tools)

    def _build_default_team_agent(self, model: Any) -> Any:
        from app.agent import build_workflow

        return build_workflow(model, kb_search=self.kb_search_fn)

    def _build_default_publish_review_agent(self, model: Any) -> Any:
        from app.agent import build_publish_workflow

        return build_publish_workflow(model, kb_search=self.kb_search_fn)

    @staticmethod
    def _publish_request_from_recipe(recipe: dict[str, Any]) -> str:
        title = str(recipe.get("title") or "").strip()
        description = str(recipe.get("description") or "").strip()
        return "\n".join(
            part
            for part in [
                f"Назва рецепта: {title}" if title else "",
                f"Опис: {description}" if description else "",
                "Завдання: перевірити рецепт перед публікацією.",
            ]
            if part
        ).strip()

    def _review_recipe_with_pipeline(
        self,
        *,
        recipe: dict[str, Any],
        report_json: dict[str, Any] | None,
    ) -> tuple[RecipeReviewResult, dict[str, Any]]:
        translations = None
        if isinstance(report_json, dict):
            value = report_json.get("translations")
            if isinstance(value, dict):
                translations = value

        payload = {
            "request": self._publish_request_from_recipe(recipe),
            "recipe": recipe,
            "translations": translations,
        }
        result = self.runner_fn(self.publish_review_agent, json.dumps(payload, ensure_ascii=False), None)
        state = result.state or {}
        pipeline_report = dict(state.get("report_json") or {})

        decision = pipeline_report.get("decision_raw") if isinstance(pipeline_report.get("decision_raw"), dict) else {}
        quality = pipeline_report.get("quality_report") if isinstance(pipeline_report.get("quality_report"), dict) else {}

        issues_raw = quality.get("issues") if isinstance(quality, dict) else []
        issues: list[str] = []
        if isinstance(issues_raw, list):
            for issue in issues_raw:
                if not isinstance(issue, dict):
                    continue
                message = str(issue.get("message") or "").strip()
                severity = str(issue.get("severity") or "").strip()
                category = str(issue.get("category") or "").strip()
                if message:
                    issues.append(f"[{category}/{severity}] {message}" if severity or category else message)

        approved = bool(decision.get("approved")) and str(decision.get("route") or "").strip().lower() == "done"
        reviewed_recipe = pipeline_report.get("draft") if isinstance(pipeline_report.get("draft"), dict) else recipe
        review = RecipeReviewResult(
            recipe=reviewed_recipe,
            issues=issues,
            auto_fixed=(reviewed_recipe != recipe),
            review_status="ready" if approved and not issues else "needs_user_fix",
        )
        return review, pipeline_report

    def ask(self, question: str) -> AskResult:
        if self.kb_agent is None:
            text = self.kb_search_fn(question)
            sources = extract_sources(text)
            run_id = self.storage.add_run(
                kind="ask",
                input_text=question,
                output_text=text,
                llm_calls=0,
                tokens=0,
                seconds=0.0,
                details={"sources": sources, "mode": "direct_kb_search"},
            )
            return AskResult(run_id=run_id, answer=text, sources=sources)

        result = self.runner_fn(self.kb_agent, question, None)
        answer = result.final_text or (result.tool_outputs[-1] if result.tool_outputs else "")
        raw_sources = "\n".join(result.tool_outputs + [answer])
        sources = extract_sources(raw_sources)
        run_id = self.storage.add_run(
            kind="ask",
            input_text=question,
            output_text=answer,
            llm_calls=sum(result.llm_calls.values()),
            tokens=result.tokens,
            seconds=result.seconds,
            details={"sources": sources, "tool_outputs": result.tool_outputs, "trace": result.trace, "llm_trace": result.llm_trace},
        )
        return AskResult(run_id=run_id, answer=answer, sources=sources)

    def run_team(self, request: str, on_event: Callable[[dict[str, Any]], None] | None = None) -> TeamResult:
        result = self.runner_fn(self.team_agent, request, on_event)
        report_json = dict(result.state.get("report_json") or {})
        report_md = str(result.state.get("report_md") or result.final_text or "")
        kb_context = str(result.state.get("kb_context") or "")

        run_id = self.storage.add_run(
            kind="team",
            input_text=request,
            output_text=report_md,
            llm_calls=sum(result.llm_calls.values()),
            tokens=result.tokens,
            seconds=result.seconds,
            details={
                "report_json": report_json,
                "trace": result.trace,
                "llm_trace": result.llm_trace,
                "kb_context": kb_context,
                "llm_calls": result.llm_calls,
            },
        )

        try:
            trace_bundle_path = save_team_trace_bundle(
                self.trace_dir,
                run_id=run_id,
                request=request,
                report_md=report_md,
                report_json=report_json,
                kb_context=kb_context,
                trace=result.trace,
                llm_trace=result.llm_trace,
            )
            self.storage.set_saved_path(run_id, str(trace_bundle_path))
        except Exception:
            # Trace export must not break main generation flow.
            pass

        return TeamResult(
            run_id=run_id,
            report_json=report_json,
            report_md=report_md,
            trace=result.trace,
            llm_trace=result.llm_trace,
            kb_context=kb_context,
        )

    def save_note(
        self,
        *,
        title: str,
        fact_text: str,
        source: str = "",
        related_run_id: str | None = None,
    ) -> dict[str, str]:
        note_title = title.strip()
        note_fact = fact_text.strip()
        if not note_title:
            raise ValueError("Назва нотатки є обов'язковою.")
        if not note_fact:
            raise ValueError("Текст факту є обов'язковим.")

        lines = ["## Факт", note_fact]
        if source.strip():
            lines.extend(["", f"Джерело: {source.strip()}"])
        if related_run_id:
            lines.extend(["", f"Пов'язаний запуск: {related_run_id}"])

        path = save_to_vault(self.vault_path, title=note_title, body_markdown="\n\n".join(lines))

        # Keep vector index up-to-date so the note is searchable right away.
        self.sync_kb_index()

        if related_run_id:
            record = self.storage.get_run(related_run_id)
            if record is not None:
                self.storage.set_saved_path(related_run_id, str(path))

        return {
            "note_path": str(path),
            "title": note_title,
            "fact_text": note_fact,
        }

    def _review_recipe(self, recipe: dict[str, Any]) -> RecipeReviewResult:
        candidate = {
            "title": str(recipe.get("title") or "").strip(),
            "description": str(recipe.get("description") or "").strip(),
            "ingredients": list(recipe.get("ingredients") or []),
            "steps": [str(step) for step in (recipe.get("steps") or [])],
            "cooking_time_minutes": int(recipe.get("cooking_time_minutes") or 0),
        }
        fixed = self._auto_fix_recipe(candidate)
        issues = validate_draft_payload(fixed)
        status = "ready" if not issues else "needs_user_fix"
        return RecipeReviewResult(
            recipe=fixed,
            issues=issues,
            auto_fixed=(fixed != candidate),
            review_status=status,
        )

    def _save_reviewed_recipe_to_db(
        self,
        *,
        reviewed_recipe: dict[str, Any],
        source_run_id: str | None = None,
        created_by_user_id: int | None = None,
        report_json: dict[str, Any] | None = None,
    ) -> int:
        return self.storage.save_recipe(
            recipe=reviewed_recipe,
            report_json=report_json,
            source_run_id=source_run_id,
            created_by_user_id=created_by_user_id,
            review_status="saved",
        )

    def review_and_save_recipe_to_db(
        self,
        *,
        recipe: dict[str, Any],
        source_run_id: str | None = None,
        created_by_user_id: int | None = None,
        report_json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        try:
            review, pipeline_report = self._review_recipe_with_pipeline(
                recipe=recipe,
                report_json=report_json,
            )
        except Exception as exc:
            review = RecipeReviewResult(
                recipe=recipe,
                issues=[f"AI validation failed: {exc}"],
                auto_fixed=False,
                review_status="needs_user_fix",
            )
            pipeline_report = {}

        if review.issues:
            return {
                "saved": False,
                "review": review,
                "message": "Рецепт потребує виправлень перед збереженням.",
            }

        merged_report_json: dict[str, Any] = dict(report_json or {})
        if pipeline_report:
            merged_report_json["publish_validation"] = pipeline_report
            if "translations" not in merged_report_json and pipeline_report.get("translations") is not None:
                merged_report_json["translations"] = pipeline_report.get("translations")

        recipe_id = self._save_reviewed_recipe_to_db(
            reviewed_recipe=review.recipe,
            source_run_id=source_run_id,
            created_by_user_id=created_by_user_id,
            report_json=merged_report_json or report_json,
        )
        return {
            "saved": True,
            "recipe_id": recipe_id,
            "review": review,
            "message": "Рецепт збережено у SQLite.",
        }

    def list_saved_recipes(self, limit: int = 500) -> list[RecipeRecord]:
        return self.storage.list_recipes(limit)

    def get_saved_recipe(self, recipe_id: int) -> RecipeRecord | None:
        return self.storage.get_recipe(recipe_id)

    def list_ingredients_catalog(self, limit: int = 1000) -> list[dict[str, Any]]:
        return self.storage.list_ingredients_catalog(limit=limit)

    def history(self, limit: int = 200) -> dict[str, Any]:
        runs = self.storage.list_runs(limit)
        metrics = self.storage.metrics()
        return {"runs": runs, "metrics": metrics}

    def rate_run(self, run_id: str, rating: int) -> None:
        if rating not in (0, 1):
            raise ValueError("Оцінка має бути 0 (дизлайк) або 1 (лайк).")
        record = self.storage.get_run(run_id)
        if record is None:
            raise ValueError("Запуск не знайдено.")
        self.storage.set_rating(run_id, rating)

    def export_recipe_to_github_issue(self, recipe_id: int, *, exported_by: str | None = None) -> dict[str, Any]:
        record = self.storage.get_recipe(recipe_id)
        if record is None:
            raise LookupError("Recipe not found")

        token = str(os.getenv("GITHUB_TOKEN", "")).strip()
        repo = str(os.getenv("GITHUB_REPO", "")).strip()
        if not token:
            raise ValueError("Не задано GITHUB_TOKEN у .env")
        if not repo or "/" not in repo:
            raise ValueError("Не задано GITHUB_REPO у форматі owner/repo")

        api_base = str(os.getenv("GITHUB_API_BASE_URL", "https://api.github.com")).strip().rstrip("/")
        title_prefix = str(os.getenv("GITHUB_ISSUE_TITLE_PREFIX", "[Recipe]")).strip()
        labels_raw = str(os.getenv("GITHUB_ISSUE_LABELS", "recipe,from-app")).strip()
        labels = [label.strip() for label in labels_raw.split(",") if label.strip()]

        issue_title = f"{title_prefix} #{record.id} {record.title}".strip()
        issue_body = self._build_recipe_issue_body(record, exported_by=exported_by)

        payload: dict[str, Any] = {
            "title": issue_title,
            "body": issue_body,
        }
        if labels:
            payload["labels"] = labels

        url = f"{api_base}/repos/{repo}/issues"
        headers = {
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
        }

        try:
            response = requests.post(url, headers=headers, json=payload, timeout=30)
        except requests.RequestException as exc:
            raise RuntimeError("Не вдалося підключитися до GitHub API") from exc

        response_data: dict[str, Any]
        try:
            response_data = response.json()
        except ValueError:
            response_data = {}

        if response.status_code >= 400:
            message = str(response_data.get("message") or f"HTTP {response.status_code}")
            raise RuntimeError(f"GitHub API error: {message}")

        return {
            "recipe_id": record.id,
            "repository": repo,
            "issue_number": response_data.get("number"),
            "issue_url": str(response_data.get("html_url") or ""),
            "issue_api_url": str(response_data.get("url") or ""),
        }

    @staticmethod
    def _build_recipe_issue_body(record: RecipeRecord, *, exported_by: str | None = None) -> str:
        lines: list[str] = [
            f"## Recipe #{record.id}: {record.title}",
            "",
            f"- Cooking time: {record.cooking_time_minutes} min",
            f"- Review status: {record.review_status}",
            f"- Created by: {record.created_by_user_name or '-'}",
            f"- Source run id: {record.source_run_id or '-'}",
            f"- Exported from app by: {exported_by or '-'}",
            "",
            "## Ingredients",
            "",
        ]

        if record.ingredients:
            for item in record.ingredients:
                if not isinstance(item, dict):
                    continue
                name = str(item.get("name") or "").strip()
                if not name:
                    continue
                quantity = item.get("quantity")
                unit = str(item.get("unit") or "").strip()
                if quantity is not None and unit:
                    lines.append(f"- {name}: {quantity} {unit}")
                elif quantity is not None:
                    lines.append(f"- {name}: {quantity}")
                else:
                    lines.append(f"- {name}")
        else:
            lines.append("- (not specified)")

        lines.extend(["", "## Steps", ""])
        if record.steps:
            for idx, step in enumerate(record.steps, start=1):
                lines.append(f"{idx}. {step}")
        else:
            lines.append("1. (not specified)")

        return "\n".join(lines).strip() + "\n"

    @staticmethod
    def _auto_fix_recipe(recipe: dict[str, Any]) -> dict[str, Any]:
        fixed = {
            "title": str(recipe.get("title") or "").strip(),
            "description": str(recipe.get("description") or "").strip(),
            "ingredients": [],
            "steps": [],
            "cooking_time_minutes": int(recipe.get("cooking_time_minutes") or 0),
        }

        if not fixed["description"]:
            title = fixed["title"] or "Страва"
            fixed["description"] = f"Домашній рецепт страви '{title}' з покроковим приготуванням."

        for ingredient in recipe.get("ingredients") or []:
            item = dict(ingredient)
            item["name"] = str(item.get("name") or "").strip().lower()
            try:
                item["quantity"] = float(item.get("quantity") or 0)
            except (TypeError, ValueError):
                item["quantity"] = 0
            item["unit"] = str(item.get("unit") or "").strip()
            item["type"] = str(item.get("type") or "").strip() or "main"
            if "id" not in item:
                item["id"] = None
            if "parent_id" not in item:
                item["parent_id"] = None
            fixed["ingredients"].append(item)

        steps = [str(step).strip() for step in (recipe.get("steps") or []) if str(step).strip()]
        for step in steps:
            if len(step) < MIN_STEP_CHARS:
                fixed_step = f"{step} Деталізація: опишіть підготовку інгредієнтів, температуру, час етапу та критерії готовності."
            else:
                fixed_step = step
            fixed["steps"].append(fixed_step)

        while len(fixed["steps"]) < MIN_STEPS:
            fixed["steps"].append(
                "Додатковий крок: виконайте проміжну перевірку смаку, текстури та температури, "
                "за потреби скоригуйте приправи і підготуйте страву до подачі."
            )

        if fixed["cooking_time_minutes"] <= 0:
            fixed["cooking_time_minutes"] = 30
        return fixed



def extract_sources(text: str) -> list[str]:
    unique: list[str] = []
    seen = set()
    for match in SOURCE_RE.findall(text or ""):
        if match not in seen:
            seen.add(match)
            unique.append(match)
    return unique



def build_service_from_env() -> WorkbenchService:
    load_env_file()
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    db_path = os.getenv("WORKBENCH_DB", "workbench.db")
    vault_path = Path(os.getenv("KB_CHAT_VAULT", ".")).expanduser().resolve()

    kb_tools = None
    try:
        from kb.tools import build_tools

        kb_tools = build_tools()
    except Exception:
        kb_tools = None

    return WorkbenchService(
        model=model_name,
        storage=RunStorage(db_path),
        vault_path=vault_path,
        kb_tools=kb_tools,
    )


def build_service_from_env_overrides(
    *,
    kb_vault_override: str | None = None,
    kb_collection_override: str | None = None,
    chroma_path_override: str | None = None,
    notes_vault_override: str | None = None,
) -> WorkbenchService:
    load_env_file()
    model_name = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
    db_path = os.getenv("WORKBENCH_DB", "workbench.db")
    vault_path = Path(notes_vault_override or os.getenv("KB_CHAT_VAULT", ".")).expanduser().resolve()

    kb_tools = None
    previous_env = {
        "KB_CHAT_VAULT": os.getenv("KB_CHAT_VAULT"),
        "KB_CHAT_COLLECTION": os.getenv("KB_CHAT_COLLECTION"),
        "CHROMA_PATH": os.getenv("CHROMA_PATH"),
    }

    if kb_vault_override:
        os.environ["KB_CHAT_VAULT"] = kb_vault_override
    if kb_collection_override:
        os.environ["KB_CHAT_COLLECTION"] = kb_collection_override
    if chroma_path_override:
        os.environ["CHROMA_PATH"] = chroma_path_override

    try:
        from kb.tools import build_tools

        kb_tools = build_tools()
    except Exception:
        kb_tools = None
    finally:
        for key, old_value in previous_env.items():
            if old_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old_value

    return WorkbenchService(
        model=model_name,
        storage=RunStorage(db_path),
        vault_path=vault_path,
        kb_tools=kb_tools,
    )
