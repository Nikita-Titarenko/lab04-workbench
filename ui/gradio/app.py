from __future__ import annotations

import json
import os
from typing import Any

import gradio as gr
import requests

API_BASE_URL = os.getenv("APP_API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")

CUSTOM_CSS = """
:root {
    --bg-0: #0b0b0d;
    --panel: #151821;
    --panel-2: #11141c;
    --line: #2b313d;
    --text: #ffffff;
    --muted: #aab1bf;
    --accent: #ff7a2f;
    --accent-2: #e05c17;
}

.gradio-container {
    background: var(--bg-0) !important;
    color: var(--text) !important;
}

.shell {
    max-width: 1220px;
    margin: 0 auto;
    padding: 16px 8px 28px;
}

.app-title {
    font-size: 36px;
    font-weight: 800;
    color: var(--text);
    margin: 0;
}

.app-subtitle {
    margin-top: 2px;
    color: var(--muted);
    font-size: 14px;
}

.rb-card {
    border: 1px solid var(--line);
    border-radius: 18px;
    padding: 14px;
    background: linear-gradient(180deg, var(--panel) 0%, var(--panel-2) 100%);
    box-shadow: 0 8px 26px rgba(0, 0, 0, 0.28);
}

.rb-card h2,
.rb-card h3,
.rb-card p,
.rb-card label,
.rb-card .prose {
    color: var(--text) !important;
}

.muted {
    color: var(--muted);
}

.gradio-container .tab-nav button {
    border-radius: 12px !important;
    border: 1px solid #3a4353 !important;
    color: #e7ebf3 !important;
    background: linear-gradient(180deg, #1a1f2b 0%, #131822 100%) !important;
}

.gradio-container .tab-nav button.selected {
    border-color: var(--accent-2) !important;
    background: linear-gradient(180deg, var(--accent) 0%, var(--accent-2) 100%) !important;
    color: #fff8f3 !important;
}

.gradio-container button.primary {
    border: 1px solid var(--accent-2) !important;
    background: linear-gradient(180deg, var(--accent) 0%, var(--accent-2) 100%) !important;
    color: #fff8f3 !important;
}

.gradio-container button.secondary {
    border: 1px solid #3a4353 !important;
    background: linear-gradient(180deg, #1a1f2b 0%, #131822 100%) !important;
    color: #e7ebf3 !important;
}

.gradio-container textarea,
.gradio-container input,
.gradio-container .gr-box,
.gradio-container .block {
    border-color: var(--line) !important;
}
"""


def _request(
    method: str,
    path: str,
    *,
    token: str | None = None,
    payload: dict[str, Any] | None = None,
    params: dict[str, Any] | None = None,
    timeout: int = 60,
) -> dict[str, Any]:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    response = requests.request(
        method=method,
        url=f"{API_BASE_URL}{path}",
        headers=headers,
        json=payload,
        params=params,
        timeout=timeout,
    )

    try:
        data = response.json()
    except ValueError:
        data = {}

    if response.status_code >= 400:
        detail = data.get("detail") if isinstance(data, dict) else None
        raise ValueError(str(detail or f"HTTP {response.status_code}"))
    return data if isinstance(data, dict) else {}


def login(email: str, password: str):
    data = _request("POST", "/auth/login", payload={"email": email, "password": password})
    token = str(data.get("access_token") or "")
    user = data.get("user") if isinstance(data.get("user"), dict) else {}
    return token, user, f"Увійшли як: {user.get('email', '-') }"


def register(name: str, email: str, password: str):
    data = _request("POST", "/auth/register", payload={"name": name, "email": email, "password": password})
    token = str(data.get("access_token") or "")
    user = data.get("user") if isinstance(data.get("user"), dict) else {}
    return token, user, f"Реєстрацію завершено: {user.get('email', '-') }"


def ask_kb(question: str, token: str):
    if not question.strip():
        return "", ""
    data = _request("POST", "/api/ask", token=token, payload={"question": question})
    answer = str(data.get("answer") or "")
    sources = "\n".join([str(item) for item in (data.get("sources") or [])])
    return answer, sources


def run_team(prompt: str, token: str):
    if not prompt.strip():
        return "", "", "", "", 30, "", ""
    data = _request("POST", "/api/team/generate", token=token, payload={"request": prompt}, timeout=600)
    report_md = str(data.get("report_md") or "")
    report_json = dict(data.get("report_json") or {})
    draft = dict(report_json.get("draft") or {})

    title = str(draft.get("title") or "")
    description = str(draft.get("description") or "")
    cooking_time = int(draft.get("cooking_time_minutes") or 30)
    ingredients_lines = []
    for item in draft.get("ingredients") or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        if not name:
            continue
        qty = item.get("quantity")
        unit = str(item.get("unit") or "").strip()
        if qty is not None and unit:
            ingredients_lines.append(f"- {name}: {qty} {unit}")
        elif qty is not None:
            ingredients_lines.append(f"- {name}: {qty}")
        else:
            ingredients_lines.append(f"- {name}")

    steps = draft.get("steps") or []
    step_lines = [str(step).strip() for step in steps if str(step).strip()]

    run_id = str(data.get("run_id") or "")
    return (
        report_md,
        json.dumps(report_json, ensure_ascii=False, indent=2),
        title,
        description,
        cooking_time,
        "\n".join(ingredients_lines),
        "\n".join(step_lines),
        run_id,
    )


def _parse_ingredients(raw: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for line in (raw or "").splitlines():
        text = line.strip().lstrip("-").strip()
        if not text:
            continue
        items.append({"name": text, "quantity": 1, "unit": "шт", "type": "main"})
    return items


def _parse_steps(raw: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for line in (raw or "").splitlines():
        text = line.strip()
        if not text:
            continue
        items.append({"title": text, "description": ""})
    return items


def publish_recipe(
    token: str,
    source_run_id: str,
    title: str,
    description: str,
    cooking_time: int,
    ingredients_text: str,
    steps_text: str,
):
    recipe_payload = {
        "title": str(title or ""),
        "description": str(description or ""),
        "cooking_time_minutes": int(cooking_time or 30),
        "ingredients": _parse_ingredients(ingredients_text),
        "steps": [item.get("title", "") for item in _parse_steps(steps_text)],
    }
    data = _request(
        "POST",
        "/api/recipes/review-save",
        token=token,
        payload={"recipe": recipe_payload, "source_run_id": source_run_id or None, "report_json": None},
    )
    if data.get("saved"):
        return f"Збережено. Recipe ID: {data.get('recipe_id')}"
    return str(data.get("message") or "Не вдалося зберегти рецепт")


def list_recipes(token: str):
    data = _request("GET", "/api/recipes", token=token, params={"limit": 200})
    rows = []
    for recipe in data.get("recipes") or []:
        if not isinstance(recipe, dict):
            continue
        rows.append(
            {
                "id": recipe.get("id"),
                "title": recipe.get("title"),
                "author": recipe.get("created_by_user_name"),
                "status": recipe.get("review_status"),
                "time_min": recipe.get("cooking_time_minutes"),
            }
        )
    return rows


def get_history(token: str):
    data = _request("GET", "/api/history", token=token, params={"limit": 200})
    metrics = data.get("metrics") or {}
    runs = data.get("runs") or []
    return (
        f"Запусків: {metrics.get('total_runs', 0)} | Сер. час: {metrics.get('avg_seconds', 0)} с | Позитивні: {round(float(metrics.get('positive_share', 0))*100, 1)}%",
        runs,
    )


def rate_run(token: str, run_id: str, rating: int):
    _request(
        "POST",
        "/api/runs/rate",
        token=token,
        payload={"run_id": str(run_id or "").strip(), "rating": int(rating)},
    )
    return "Оцінку збережено"


def get_recipe_by_id(token: str, recipe_id: int):
    data = _request("GET", f"/api/recipes/{int(recipe_id)}", token=token)
    recipe = data.get("recipe") if isinstance(data.get("recipe"), dict) else {}
    return json.dumps(recipe, ensure_ascii=False, indent=2)


def export_recipe_to_issue(token: str, recipe_id: int):
    data = _request("POST", f"/api/recipes/{int(recipe_id)}/export/github-issue", token=token)
    issue_url = str(data.get("issue_url") or "").strip()
    issue_number = data.get("issue_number")
    if issue_url:
        return f"Створено Issue #{issue_number}: {issue_url}"
    return "Рецепт експортовано в GitHub Issue"


def save_note(token: str, title: str, fact_text: str, source: str, related_run_id: str):
    data = _request(
        "POST",
        "/api/notes/save",
        token=token,
        payload={
            "title": title,
            "fact_text": fact_text,
            "source": source,
            "related_run_id": related_run_id or None,
        },
    )
    saved = data.get("saved") or {}
    return f"Збережено: {saved.get('note_path', '-') }"


def build_gradio_app() -> gr.Blocks:
    with gr.Blocks(title="Lab04 Workbench (Gradio)", css=CUSTOM_CSS) as demo:
        token_state = gr.State("")
        user_state = gr.State({})
        last_run_id = gr.State("")

        gr.Markdown(
            """
<div class="shell">
  <h1 class="app-title">Sizzle</h1>
  <div class="app-subtitle">Lab04 Workbench: база знань, генерація рецептів, історія та модерація</div>
</div>
"""
        )

        with gr.Tab("Логін / Реєстрація"):
            with gr.Row():
                with gr.Column(elem_classes=["rb-card"]):
                    gr.Markdown("## Логін")
                    login_email = gr.Textbox(label="Пошта")
                    login_password = gr.Textbox(label="Пароль", type="password")
                    login_btn = gr.Button("Увійти", variant="primary")
                with gr.Column(elem_classes=["rb-card"]):
                    gr.Markdown("## Реєстрація")
                    reg_name = gr.Textbox(label="Ім'я")
                    reg_email = gr.Textbox(label="Пошта")
                    reg_password = gr.Textbox(label="Пароль", type="password")
                    reg_btn = gr.Button("Зареєструватися", variant="secondary")
            auth_status = gr.Markdown("<span class='muted'>Не авторизовано</span>")

            login_btn.click(login, inputs=[login_email, login_password], outputs=[token_state, user_state, auth_status])
            reg_btn.click(register, inputs=[reg_name, reg_email, reg_password], outputs=[token_state, user_state, auth_status])

        with gr.Tab("База знань"):
            with gr.Group(elem_classes=["rb-card"]):
                kb_q = gr.Textbox(label="Питання", lines=3)
                kb_a = gr.Markdown(label="Відповідь")
                kb_s = gr.Textbox(label="Джерела", lines=4)
                kb_ask_btn = gr.Button("Запитати", variant="primary")
            kb_ask_btn.click(ask_kb, inputs=[kb_q, token_state], outputs=[kb_a, kb_s])

        with gr.Tab("Створення рецепту"):
            with gr.Row():
                with gr.Column(scale=5, elem_classes=["rb-card"]):
                    team_prompt = gr.Textbox(label="Запит для ШІ", lines=4)
                    team_btn = gr.Button("Згенерувати рецепт", variant="primary")
                    team_report = gr.Markdown(label="Звіт")
                    team_json = gr.Code(label="report.json", language="json")
                with gr.Column(scale=6, elem_classes=["rb-card"]):
                    recipe_title = gr.Textbox(label="Назва")
                    recipe_desc = gr.Textbox(label="Опис", lines=3)
                    recipe_time = gr.Number(label="Час приготування (хв)", value=30)
                    recipe_ing = gr.Textbox(label="Інгредієнти (по рядку)", lines=8)
                    recipe_steps = gr.Textbox(label="Кроки (по рядку)", lines=8)
                    publish_btn = gr.Button("Опублікувати рецепт", variant="secondary")
                    publish_status = gr.Markdown()

            team_btn.click(
                run_team,
                inputs=[team_prompt, token_state],
                outputs=[team_report, team_json, recipe_title, recipe_desc, recipe_time, recipe_ing, recipe_steps, last_run_id],
            )
            publish_btn.click(
                publish_recipe,
                inputs=[token_state, last_run_id, recipe_title, recipe_desc, recipe_time, recipe_ing, recipe_steps],
                outputs=[publish_status],
            )

        with gr.Tab("Рецепти"):
            with gr.Group(elem_classes=["rb-card"]):
                recipes_btn = gr.Button("Оновити список", variant="secondary")
                recipes_table = gr.Dataframe(label="Рецепти")
            recipes_btn.click(list_recipes, inputs=[token_state], outputs=[recipes_table])

            with gr.Group(elem_classes=["rb-card"]):
                recipe_id = gr.Number(label="Recipe ID", precision=0)
                recipe_open_btn = gr.Button("Відкрити рецепт", variant="secondary")
                recipe_json = gr.Code(label="recipe.json", language="json")
            recipe_open_btn.click(get_recipe_by_id, inputs=[token_state, recipe_id], outputs=[recipe_json])

            with gr.Group(elem_classes=["rb-card"]):
                recipe_export_btn = gr.Button("Експорт у GitHub Issue", variant="primary")
                recipe_export_status = gr.Markdown()
            recipe_export_btn.click(export_recipe_to_issue, inputs=[token_state, recipe_id], outputs=[recipe_export_status])

        with gr.Tab("Історія і метрики"):
            with gr.Group(elem_classes=["rb-card"]):
                history_btn = gr.Button("Оновити", variant="secondary")
                history_metrics = gr.Markdown()
                history_table = gr.Dataframe(label="Запуски")
            history_btn.click(get_history, inputs=[token_state], outputs=[history_metrics, history_table])

            with gr.Group(elem_classes=["rb-card"]):
                rate_run_id = gr.Textbox(label="Run ID")
                rate_value = gr.Radio(choices=[1, -1], value=1, label="Оцінка")
                rate_btn = gr.Button("Зберегти оцінку", variant="primary")
                rate_status = gr.Markdown()
            rate_btn.click(rate_run, inputs=[token_state, rate_run_id, rate_value], outputs=[rate_status])

        with gr.Tab("Збереження факту"):
            with gr.Group(elem_classes=["rb-card"]):
                note_title = gr.Textbox(label="Назва")
                note_text = gr.Textbox(label="Факт", lines=5)
                note_source = gr.Textbox(label="Джерело")
                note_run = gr.Textbox(label="Пов'язаний run_id")
                note_btn = gr.Button("Зберегти факт", variant="primary")
                note_status = gr.Markdown()
            note_btn.click(save_note, inputs=[token_state, note_title, note_text, note_source, note_run], outputs=[note_status])

    return demo


def launch_gradio() -> None:
    app = build_gradio_app()
    app.launch(server_name="0.0.0.0", server_port=int(os.getenv("GRADIO_PORT", "7860")))
