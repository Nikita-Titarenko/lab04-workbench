from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import requests
import streamlit as st

from .pipeline import extract_stage_key, format_pipeline_step_name, format_pipeline_step_text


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


class ApiService:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def _request(
        self,
        method: str,
        path: str,
        *,
        payload: dict[str, Any] | None = None,
        params: dict[str, Any] | None = None,
        auth: bool = True,
        timeout: int = 60,
    ) -> dict[str, Any]:
        headers = {"Content-Type": "application/json"}
        if auth:
            token = str(st.session_state.get("auth_token") or "").strip()
            if not token:
                raise ValueError("Відсутній токен авторизації.")
            headers["Authorization"] = f"Bearer {token}"

        try:
            response = requests.request(
                method=method,
                url=f"{self.base_url}{path}",
                headers=headers,
                json=payload,
                params=params,
                timeout=timeout,
            )
        except requests.RequestException as exc:
            raise ValueError("Не вдалося підключитися до API. Перевірте, що FastAPI запущений.") from exc

        try:
            data = response.json()
        except ValueError:
            data = {}

        if response.status_code >= 400:
            detail = data.get("detail") if isinstance(data, dict) else None
            raise ValueError(str(detail or f"HTTP {response.status_code}"))
        return data if isinstance(data, dict) else {}

    def login(self, *, email: str, password: str) -> dict[str, Any]:
        return self._request("POST", "/auth/login", payload={"email": email, "password": password}, auth=False)

    def register(self, *, email: str, password: str, name: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/auth/register",
            payload={"email": email, "password": password, "name": name},
            auth=False,
        )

    def me(self) -> dict[str, Any]:
        return self._request("GET", "/auth/me", auth=True)

    def ask(self, question: str) -> AskResult:
        data = self._request("POST", "/api/ask", payload={"question": question}, auth=False)
        return AskResult(
            run_id=str(data.get("run_id") or ""),
            answer=str(data.get("answer") or ""),
            sources=[str(item) for item in (data.get("sources") or [])],
        )

    def run_team(self, request: str, on_event: Any | None = None) -> TeamResult:
        if on_event is not None:
            on_event({"label": "Запит до API", "text": "Надсилаємо запит на генерацію"})
        token = str(st.session_state.get("auth_token") or "").strip()
        if not token:
            raise ValueError("Відсутній токен авторизації.")

        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {token}",
        }
        data: dict[str, Any] | None = None
        streamed_stage_keys: set[str] = set()

        try:
            with requests.post(
                f"{self.base_url}/api/team/generate-stream",
                headers=headers,
                json={"request": request},
                timeout=600,
                stream=True,
            ) as response:
                if response.status_code >= 400:
                    detail = ""
                    try:
                        payload = response.json()
                        if isinstance(payload, dict):
                            detail = str(payload.get("detail") or "").strip()
                    except ValueError:
                        detail = ""
                    raise ValueError(detail or f"HTTP {response.status_code}")

                for line in response.iter_lines(chunk_size=1, decode_unicode=True):
                    if not line:
                        continue
                    try:
                        packet = json.loads(line)
                    except ValueError:
                        continue

                    packet_type = str(packet.get("type") or "").strip().lower()
                    if packet_type == "event":
                        event = packet.get("event")
                        if isinstance(event, dict):
                            stage_key = extract_stage_key(event)
                            if stage_key:
                                streamed_stage_keys.add(stage_key)
                            if on_event is not None:
                                on_event(event)
                    elif packet_type == "result":
                        result_payload = packet.get("result")
                        if isinstance(result_payload, dict):
                            data = result_payload
                    elif packet_type == "error":
                        raise ValueError(str(packet.get("detail") or "Помилка стрімінгу API."))
        except requests.RequestException as exc:
            raise ValueError("Не вдалося підключитися до API. Перевірте, що FastAPI запущений.") from exc

        if not isinstance(data, dict):
            raise ValueError("API не повернув фінальний результат генерації.")

        trace = list(data.get("trace") or [])
        if on_event is not None:
            emitted_stages: set[str] = set(streamed_stage_keys)
            for item in trace:
                if not isinstance(item, dict):
                    continue
                stage_key = extract_stage_key(item)
                if not stage_key or stage_key in emitted_stages:
                    continue
                emitted_stages.add(stage_key)
                on_event(
                    {
                        "label": format_pipeline_step_name(stage_key),
                        "text": format_pipeline_step_text(item),
                    }
                )
        return TeamResult(
            run_id=str(data.get("run_id") or ""),
            report_json=dict(data.get("report_json") or {}),
            report_md=str(data.get("report_md") or ""),
            trace=trace,
            llm_trace=list(data.get("llm_trace") or []),
            kb_context=str(data.get("kb_context") or ""),
        )

    def review_and_save_recipe_to_db(
        self,
        *,
        recipe: dict[str, Any],
        source_run_id: str | None = None,
        report_json: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/recipes/review-save",
            payload={"recipe": recipe, "source_run_id": source_run_id, "report_json": report_json},
            auth=True,
        )

    def save_note(self, *, title: str, fact_text: str, source: str = "", related_run_id: str | None = None) -> dict[str, Any]:
        data = self._request(
            "POST",
            "/api/notes/save",
            payload={"title": title, "fact_text": fact_text, "source": source, "related_run_id": related_run_id},
            auth=True,
        )
        return dict(data.get("saved") or {})

    def history(self, limit: int = 200) -> dict[str, Any]:
        data = self._request("GET", "/api/history", params={"limit": limit}, auth=True)
        runs = [RunRecord(**row) for row in (data.get("runs") or [])]
        return {"runs": runs, "metrics": dict(data.get("metrics") or {})}

    def list_saved_recipes(self, limit: int = 500) -> list[RecipeRecord]:
        data = self._request("GET", "/api/recipes", params={"limit": limit}, auth=False)
        return [RecipeRecord(**row) for row in (data.get("recipes") or [])]

    def get_saved_recipe(self, recipe_id: int) -> RecipeRecord | None:
        try:
            data = self._request("GET", f"/api/recipes/{int(recipe_id)}", auth=False)
        except ValueError as exc:
            if "Recipe not found" in str(exc):
                return None
            raise
        row = data.get("recipe")
        if not isinstance(row, dict):
            return None
        return RecipeRecord(**row)

    def list_ingredients_catalog(self, limit: int = 1000) -> list[dict[str, Any]]:
        data = self._request("GET", "/api/ingredients", params={"limit": limit}, auth=True)
        return [dict(item) for item in (data.get("ingredients") or []) if isinstance(item, dict)]

    def export_recipe_to_github_issue(self, recipe_id: int) -> dict[str, Any]:
        return self._request("POST", f"/api/recipes/{int(recipe_id)}/export/github-issue", auth=True)

    def rate_run(self, run_id: str, rating: int) -> None:
        self._request(
            "POST",
            "/api/runs/rate",
            payload={"run_id": str(run_id), "rating": int(rating)},
            auth=True,
        )
