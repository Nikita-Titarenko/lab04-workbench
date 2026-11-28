"""Streamlit workbench UI with 3 tabs: KB chat, team run, history."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

from app.env import load_env_file
from .api import ApiService, AskResult, RecipeRecord, RunRecord, TeamResult

# Ensure .env is loaded before config checks and module-level env reads.
if os.getenv("WORKBENCH_SKIP_ENV_FILE", "").strip().lower() not in {"1", "true", "yes"}:
    load_env_file()

MAX_TEAM_RUNS = int(os.getenv("MAX_TEAM_RUNS", "5"))
API_BASE_URL = os.getenv("APP_API_BASE_URL", "http://127.0.0.1:8000")


@st.cache_resource
def get_service() -> ApiService:
    return ApiService(API_BASE_URL)


def _ensure_state() -> None:
    st.session_state.setdefault("chat_messages", [])
    st.session_state.setdefault("team_runs", 0)
    st.session_state.setdefault("last_team", None)
    st.session_state.setdefault("last_save", None)
    st.session_state.setdefault("editable_recipe", None)
    st.session_state.setdefault("recipe_review", None)
    st.session_state.setdefault("auth_user", None)
    st.session_state.setdefault("auth_token", "")
    st.session_state.setdefault("current_page", "База знань")
    st.session_state.setdefault("auth_notice", "")
    st.session_state.setdefault("clear_local_storage_token", False)
    st.session_state.setdefault("selected_recipe_id", None)
    st.session_state.setdefault("rb_selected_ingredient", "")
    st.session_state.setdefault("last_generation_events", [])
    st.session_state.setdefault("rb_form_language", "uk")
    st.session_state.setdefault("run_ratings", {})
    st.session_state.setdefault("last_saved_recipe_id", None)
    st.session_state.setdefault("recipe_view_initialized_id", None)


def _set_page(page: str) -> None:
    st.session_state["current_page"] = page


def _is_admin() -> bool:
    user = st.session_state.get("auth_user")
    return bool(isinstance(user, dict) and user.get("is_admin"))


def _is_authenticated() -> bool:
    user = st.session_state.get("auth_user")
    return isinstance(user, dict) and bool(user.get("email"))


def _redirect_to_login_if_unauthorized(exc: Exception, *, notice: str = "Потрібна авторизація для цієї дії.") -> bool:
    message = str(exc).strip().lower()
    unauthorized_markers = [
        "відсутній токен авторизації",
        "missing authorization",
        "invalid authorization",
        "invalid token",
        "user not found",
        "http 401",
    ]
    if not any(marker in message for marker in unauthorized_markers):
        return False

    st.session_state["auth_user"] = None
    st.session_state["auth_token"] = ""
    st.session_state["clear_local_storage_token"] = True
    st.session_state["auth_notice"] = notice
    _set_page("Логін")
    st.rerun()
    return True


def _render_local_storage_js(script: str) -> None:
    components.html(f"<script>{script}</script>", height=0, width=0)


def _format_simple_date(value: str) -> str:
    raw = str(value or "").strip()
    if not raw:
        return "-"
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).strftime("%d.%m.%Y")
    except ValueError:
        return raw[:10]


def _resolve_source_to_web_note_url(source: str) -> tuple[str, str] | None:
    raw = str(source or "").strip()
    if not raw:
        return None

    if raw.startswith("[[") and raw.endswith("]]"):
        raw = raw[2:-2].strip()

    if "|" in raw:
        target, alias = raw.split("|", 1)
        label = alias.strip() or target.strip()
    else:
        target = raw
        label = raw

    note_part = target.split("#", 1)[0].strip()
    if not note_part:
        return None

    url = f"{API_BASE_URL.rstrip('/')}/api/notes/content?source={quote(target.strip(), safe='')}"
    return label, url


def _linkify_answer_wikilinks(answer_text: str) -> str:
    text = str(answer_text or "")

    def repl(match: re.Match[str]) -> str:
        source = match.group(1)
        resolved = _resolve_source_to_web_note_url(source)
        if not resolved:
            return match.group(0)
        label, uri = resolved
        return f"[{label}]({uri})"

    return re.sub(r"\[\[([^\]]+)\]\]", repl, text)


def _render_source_links(sources: list[str]) -> None:
    if not sources:
        return

    links: list[str] = []
    fallback: list[str] = []
    seen = set()
    for src in sources:
        resolved = _resolve_source_to_web_note_url(str(src))
        if resolved:
            label, uri = resolved
            item = f"[{label}]({uri})"
        else:
            item = str(src)
        if item in seen:
            continue
        seen.add(item)
        if resolved:
            links.append(item)
        else:
            fallback.append(item)

    merged = links + fallback
    if merged:
        st.markdown("**Джерела:** " + ", ".join(merged))


def _export_recipe_to_issue(service: ApiService, recipe_id: int) -> None:
    try:
        export_result = service.export_recipe_to_github_issue(recipe_id)
        issue_url = str(export_result.get("issue_url") or "").strip()
        issue_number = export_result.get("issue_number")
        if issue_url:
            st.success(f"Створено Issue #{issue_number}: {issue_url}")
        else:
            st.success("Рецепт експортовано в GitHub Issue.")
    except Exception as exc:
        if _redirect_to_login_if_unauthorized(exc):
            return
        st.error(f"Не вдалося експортувати рецепт: {exc}")


def _persist_token_to_local_storage(token: str) -> None:
    safe = json.dumps(token)
    _render_local_storage_js(
        f"window.parent.localStorage.setItem('lab04_jwt', {safe});"
    )


def _clear_token_from_local_storage() -> None:
    _render_local_storage_js("window.parent.localStorage.removeItem('lab04_jwt');")


def _restore_auth_from_local_storage(service: ApiService) -> None:
    if _is_authenticated():
        return

    token_value = str(st.session_state.get("auth_token") or "").strip()
    if not token_value:
        return

    try:
        restored = service.me()
    except Exception as exc:
        message = str(exc).strip().lower()
        token_invalid = any(
            marker in message
            for marker in [
                "invalid token",
                "user not found",
                "invalid authorization",
                "missing authorization",
                "http 401",
            ]
        )
        st.session_state["auth_user"] = None
        if token_invalid:
            st.session_state["auth_token"] = ""
            st.session_state["clear_local_storage_token"] = True
        return

    if restored and restored.get("email"):
        st.session_state["auth_user"] = {
            "id": int(restored.get("id") or 0),
            "email": str(restored.get("email") or ""),
            "name": str(restored.get("name") or ""),
            "is_admin": bool(restored.get("is_admin")),
        }
        st.session_state["auth_token"] = token_value


def _render_header() -> None:
    st.title("Sizzle")

    user = st.session_state.get("auth_user")
    if isinstance(user, dict) and user.get("email"):
        role = "адмін" if user.get("is_admin") else "користувач"
        st.caption(f"Ви увійшли як {user.get('email')} ({role})")


def _render_run_rating_controls(
    service: ApiService,
    *,
    run_id: str,
    key_prefix: str,
    prompt_text: str,
) -> int | None:
    run_key = str(run_id or "").strip()
    if not run_key:
        return None

    ratings = st.session_state.setdefault("run_ratings", {})
    current = ratings.get(run_key)

    st.caption(prompt_text)
    like_col, dislike_col = st.columns(2)
    if like_col.button("👍", key=f"{key_prefix}_like", use_container_width=True, type="primary" if current == 1 else "secondary"):
        try:
            service.rate_run(run_key, 1)
            ratings[run_key] = 1
            current = 1
        except Exception as exc:
            if _redirect_to_login_if_unauthorized(exc):
                return current
            st.error(f"Не вдалося зберегти оцінку: {exc}")

    if dislike_col.button("👎", key=f"{key_prefix}_dislike", use_container_width=True, type="primary" if current == 0 else "secondary"):
        try:
            service.rate_run(run_key, 0)
            ratings[run_key] = 0
            current = 0
        except Exception as exc:
            if _redirect_to_login_if_unauthorized(exc):
                return current
            st.error(f"Не вдалося зберегти оцінку: {exc}")

    if current == 1:
        st.caption("Оцінка: 👍")
    elif current == 0:
        st.caption("Оцінка: 👎")

    return current


def tab_login(service: ApiService) -> None:
    st.subheader("Логін")
    notice = str(st.session_state.get("auth_notice") or "").strip()
    if notice:
        st.info(notice)
        st.session_state["auth_notice"] = ""

    with st.form("login_form"):
        email = st.text_input("Пошта", key="login_email", placeholder="name@example.com")
        password = st.text_input("Пароль", type="password", key="login_password")
        submit = st.form_submit_button("Увійти")

    if submit:
        try:
            auth_result = service.login(email=email, password=password)
        except ValueError as exc:
            st.error(str(exc))
            return

        user = auth_result.get("user") if isinstance(auth_result, dict) else None
        token = str((auth_result or {}).get("access_token") or "")
        if not isinstance(user, dict) or not token:
            st.error("Невірна пошта або пароль.")
            return
        user_payload = {
            "id": int(user.get("id") or 0),
            "email": str(user.get("email") or ""),
            "name": str(user.get("name") or ""),
            "is_admin": bool(user.get("is_admin")),
        }
        st.session_state["auth_user"] = user_payload
        st.session_state["auth_token"] = token
        _persist_token_to_local_storage(token)
        _set_page("База знань")
        st.success("Вхід виконано.")
        st.rerun()


def tab_register(service: ApiService) -> None:
    st.subheader("Реєстрація")
    with st.form("register_form"):
        name = st.text_input("Ім'я", key="reg_name", placeholder="Ваше ім'я")
        email = st.text_input("Пошта", key="reg_email", placeholder="name@example.com")
        password = st.text_input("Пароль", type="password", key="reg_password")
        submit = st.form_submit_button("Зареєструватися")

    if submit:
        try:
            auth_result = service.register(email=email, password=password, name=name)
        except ValueError as exc:
            st.error(str(exc))
            return

        user = auth_result.get("user") if isinstance(auth_result, dict) else None
        token = str((auth_result or {}).get("access_token") or "")
        if not isinstance(user, dict) or not token:
            st.error("Не вдалося отримати токен після реєстрації.")
            return

        user_payload = {
            "id": int(user.get("id") or 0),
            "email": str(user.get("email") or ""),
            "name": str(user.get("name") or ""),
            "is_admin": bool(user.get("is_admin")),
        }
        st.session_state["auth_user"] = user_payload
        st.session_state["auth_token"] = token
        _persist_token_to_local_storage(token)
        _set_page("База знань")
        st.success("Реєстрацію завершено.")
        st.rerun()


def _render_global_theme_css() -> None:
    css_path = Path(__file__).resolve().parents[2] / "app" / "styles" / "global_theme.css"
    css = css_path.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def _render_recipe_builder_css() -> None:
    css_path = Path(__file__).resolve().parents[2] / "app" / "styles" / "recipe_builder.css"
    css = css_path.read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def _build_recipe_request(title: str, brief: str, cooking_time: int, ingredients: list[dict[str, Any]], steps: list[dict[str, Any]]) -> str:
        ing_lines: list[str] = []
        for item in ingredients:
                name = str(item.get("name") or "").strip()
                if not name:
                        continue
                quantity = item.get("quantity")
                unit = str(item.get("unit") or "").strip()
                ing_lines.append(f"- {name}: {quantity} {unit}".strip())

        step_lines: list[str] = []
        for idx, item in enumerate(steps, start=1):
                step_title = str(item.get("title") or "").strip()
                step_desc = str(item.get("description") or "").strip()
                merged = "; ".join(part for part in [step_title, step_desc] if part)
                if merged:
                        step_lines.append(f"{idx}. {merged}")

        return "\n".join(
                [
                        f"Назва рецепта: {title.strip()}",
                        f"Опис страви: {brief.strip()}",
                        f"Бажаний час приготування: {int(cooking_time)} хв",
                        "Інгредієнти:",
                        "\n".join(ing_lines) if ing_lines else "- (не вказано)",
                        "Кроки, які важливо врахувати:",
                        "\n".join(step_lines) if step_lines else "- (не вказано)",
                ]
        )


def _parse_ingredients_input(raw: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for line in raw.splitlines():
        text = line.strip().lstrip("-").strip()
        if not text:
            continue
        items.append({"name": text, "quantity": 1, "unit": "шт", "type": "main"})
    return items


def _parse_steps_input(raw: str) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for line in raw.splitlines():
        text = line.strip()
        if not text:
            continue
        items.append({"title": text, "description": ""})
    return items


def _build_ai_prompt_request(prompt: str) -> str:
    return "\n".join(
        [
            "Сформуй повний рецепт за запитом користувача.",
            "Спочатку створи draft, далі виконай match_ingredients_to_db та review_recipe.",
            "Поверни результат у стандартному форматі пайплайну.",
            f"Запит користувача: {prompt.strip()}",
        ]
    )


def _build_recipe_markdown(
    title: str,
    brief: str,
    cooking_time: int,
    ingredients: list[dict[str, Any]],
    steps: list[dict[str, Any]],
) -> str:
    recipe_title = title.strip() or "Рецепт"
    recipe_brief = brief.strip()

    lines: list[str] = [f"# {recipe_title}", "", f"Час приготування: {int(cooking_time)} хв", ""]
    if recipe_brief:
        lines.extend([recipe_brief, ""])

    lines.extend(["## Інгредієнти", ""])
    if ingredients:
        for ingredient in ingredients:
            name = str(ingredient.get("name") or "").strip()
            quantity = ingredient.get("quantity")
            unit = str(ingredient.get("unit") or "").strip()
            if not name:
                continue
            if quantity is not None and unit:
                lines.append(f"- {name}: {quantity} {unit}")
            elif quantity is not None:
                lines.append(f"- {name}: {quantity}")
            else:
                lines.append(f"- {name}")
    else:
        lines.append("- (не вказано)")

    lines.extend(["", "## Кроки", ""])
    if steps:
        for idx, step in enumerate(steps, start=1):
            title_text = str(step.get("title") or "").strip()
            description_text = str(step.get("description") or "").strip()
            value = "; ".join(part for part in [title_text, description_text] if part)
            if value:
                lines.append(f"{idx}. {value}")
    else:
        lines.append("1. (не вказано)")

    return "\n".join(lines).strip() + "\n"


def _parse_recipe_markdown(markdown_text: str) -> dict[str, Any]:
    text = str(markdown_text or "").strip()
    if not text:
        raise ValueError("Файл порожній.")

    lines = [line.rstrip() for line in text.splitlines()]
    title = ""
    cooking_time = 30
    brief_lines: list[str] = []
    ingredient_lines: list[str] = []
    step_lines: list[str] = []

    section = "meta"
    time_pattern = re.compile(r"^\s*Час\s+приготування\s*:\s*(\d+)\s*хв\s*$", re.IGNORECASE)

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith("# ") and not title:
            title = line[2:].strip()
            continue

        time_match = time_pattern.match(line)
        if time_match:
            cooking_time = max(1, int(time_match.group(1)))
            continue

        normalized = line.lower()
        if normalized in {"## інгредієнти", "## ingredients"}:
            section = "ingredients"
            continue
        if normalized in {"## кроки", "## steps"}:
            section = "steps"
            continue

        if section == "meta":
            brief_lines.append(line)
        elif section == "ingredients":
            item = line.lstrip("-").strip()
            if item and item != "(не вказано)":
                ingredient_lines.append(f"- {item}")
        elif section == "steps":
            item = re.sub(r"^\d+[\.)]\s*", "", line).strip()
            if item and item != "(не вказано)":
                step_lines.append(item)

    if not title:
        raise ValueError("Не вдалося знайти назву рецепта у файлі.")

    return {
        "title": title,
        "description": "\n".join(brief_lines).strip(),
        "cooking_time_minutes": cooking_time,
        "ingredients_input": "\n".join(ingredient_lines).strip(),
        "steps_input": "\n".join(step_lines).strip(),
    }


def _apply_recipe_markdown_to_form(markdown_text: str) -> None:
    parsed = _parse_recipe_markdown(markdown_text)
    st.session_state["rb_title"] = str(parsed.get("title") or "")
    st.session_state["rb_brief"] = str(parsed.get("description") or "")
    st.session_state["rb_cooking_time"] = max(1, int(parsed.get("cooking_time_minutes") or 1))
    st.session_state["rb_ingredients_input"] = str(parsed.get("ingredients_input") or "")
    st.session_state["rb_steps_input"] = str(parsed.get("steps_input") or "")


def _apply_draft_to_form(draft: dict[str, Any]) -> None:
    st.session_state["rb_title"] = str(draft.get("title") or "")

    description = str(draft.get("description") or "").strip()
    if description:
        st.session_state["rb_brief"] = description

    current_time = max(1, int(st.session_state.get("rb_cooking_time") or 30))
    cooking_time = draft.get("cooking_time_minutes")
    if isinstance(cooking_time, (int, float)) and int(cooking_time) > 0:
        st.session_state["rb_cooking_time"] = int(cooking_time)
    else:
        st.session_state["rb_cooking_time"] = current_time

    ingredient_lines: list[str] = []
    for item in draft.get("ingredients") or []:
        name = str(item.get("name") or "").strip()
        quantity = item.get("quantity")
        unit = str(item.get("unit") or "").strip()
        if not name:
            continue
        if quantity is not None and unit:
            ingredient_lines.append(f"- {name}: {quantity} {unit}")
        elif quantity is not None:
            ingredient_lines.append(f"- {name}: {quantity}")
        else:
            ingredient_lines.append(f"- {name}")
    st.session_state["rb_ingredients_input"] = "\n".join(ingredient_lines)

    steps = [str(step).strip() for step in (draft.get("steps") or []) if str(step).strip()]
    st.session_state["rb_steps_input"] = "\n".join(steps)


def _apply_translation_to_form(translation: dict[str, Any]) -> None:
    st.session_state["rb_title"] = str(translation.get("title") or "")

    # Most translation payloads don't include description/time, so keep current values.
    description = str(translation.get("description") or "").strip()
    if description:
        st.session_state["rb_brief"] = description

    cooking_time = translation.get("cooking_time_minutes")
    if isinstance(cooking_time, (int, float)) and int(cooking_time) > 0:
        st.session_state["rb_cooking_time"] = int(cooking_time)

    ingredient_lines: list[str] = []
    for item in translation.get("ingredients") or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or "").strip()
        quantity = item.get("quantity")
        unit = str(item.get("unit") or "").strip()
        if not name:
            continue
        if quantity is not None and unit:
            ingredient_lines.append(f"- {name}: {quantity} {unit}")
        elif quantity is not None:
            ingredient_lines.append(f"- {name}: {quantity}")
        else:
            ingredient_lines.append(f"- {name}")
    st.session_state["rb_ingredients_input"] = "\n".join(ingredient_lines)

    steps = [str(step).strip() for step in (translation.get("steps") or []) if str(step).strip()]
    st.session_state["rb_steps_input"] = "\n".join(steps)


def _render_translation_preview(translations: list[dict[str, Any]], *, key_prefix: str) -> None:
    if not translations:
        return

    language_options = [str(item.get("language") or "").strip().lower() for item in translations]
    language_options = [lang for lang in language_options if lang]
    if not language_options:
        return

    selected_language = st.radio(
        "Мова",
        options=language_options,
        key=f"{key_prefix}_translation_language",
        horizontal=True,
        format_func=lambda value: value.upper(),
    )
    selected = next(
        (item for item in translations if str(item.get("language") or "").strip().lower() == selected_language),
        None,
    )
    if not isinstance(selected, dict):
        return

    st.markdown(f"**{str(selected.get('title') or '').strip() or '-'}**")
    description = str(selected.get("description") or "").strip()
    if description:
        st.caption(description)

    ingredients = selected.get("ingredients") or []
    if ingredients:
        st.markdown("Інгредієнти:")
        for ingredient in ingredients:
            if not isinstance(ingredient, dict):
                continue
            name = str(ingredient.get("name") or "").strip()
            quantity = ingredient.get("quantity")
            unit = str(ingredient.get("unit") or "").strip()
            if not name:
                continue
            if quantity is not None and unit:
                st.write(f"- {name}: {quantity} {unit}")
            elif quantity is not None:
                st.write(f"- {name}: {quantity}")
            else:
                st.write(f"- {name}")

    steps = selected.get("steps") or []
    if steps:
        st.markdown("Кроки:")
        for idx, step in enumerate(steps, start=1):
            st.write(f"{idx}. {step}")


def tab_kb(service: ApiService) -> None:
    st.subheader("База знань")

    for idx, msg in enumerate(st.session_state["chat_messages"]):
        with st.chat_message(msg["role"]):
            if msg.get("role") == "assistant":
                st.markdown(_linkify_answer_wikilinks(str(msg.get("text") or "")))
            else:
                st.markdown(msg["text"])
            if msg.get("sources"):
                _render_source_links([str(item) for item in msg["sources"]])
            if msg.get("role") == "assistant":
                run_id = str(msg.get("run_id") or "").strip()
                if run_id:
                    selected = _render_run_rating_controls(
                        service,
                        run_id=run_id,
                        key_prefix=f"kb_rate_{idx}_{run_id}",
                        prompt_text="Оцініть відповідь",
                    )
                    if selected is not None:
                        st.session_state["chat_messages"][idx]["rating"] = int(selected)

    prompt = st.chat_input("Поставте запитання до бази знань")
    if not prompt:
        return

    st.session_state["chat_messages"].append({"role": "user", "text": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            response = service.ask(prompt)
            st.markdown(_linkify_answer_wikilinks(response.answer or "Відповідь порожня."))
            if response.sources:
                _render_source_links(response.sources)
            selected = _render_run_rating_controls(
                service,
                run_id=response.run_id,
                key_prefix=f"kb_rate_new_{response.run_id}",
                prompt_text="Оцініть відповідь",
            )
            st.session_state["chat_messages"].append(
                {
                    "role": "assistant",
                    "text": response.answer,
                    "sources": response.sources,
                    "run_id": response.run_id,
                    "rating": selected,
                }
            )
        except Exception as exc:
            st.error(f"Помилка чату: {exc}")


def tab_team(
    service: ApiService,
    *,
    read_only: bool = False,
    show_basil: bool = True,
    show_actions: bool = True,
    header_text: str | None = "Створення рецепту",
    show_github_export: bool = False,
    github_recipe_id: int | None = None,
    github_button_key: str = "rb_export_issue",
    report_json_override: dict[str, Any] | None = None,
) -> None:
    if not read_only:
        pending_draft = st.session_state.pop("rb_pending_draft", None)
        if isinstance(pending_draft, dict):
            _apply_draft_to_form(pending_draft)

    _render_recipe_builder_css()

    header_title = str(st.session_state.get("rb_title") or "").strip()
    header_brief = str(st.session_state.get("rb_brief") or "").strip()
    header_time = int(st.session_state.get("rb_cooking_time") or 30)
    header_ingredients = _parse_ingredients_input(str(st.session_state.get("rb_ingredients_input") or ""))
    header_steps = _parse_steps_input(str(st.session_state.get("rb_steps_input") or ""))
    header_markdown_export = _build_recipe_markdown(
        header_title,
        header_brief,
        header_time,
        header_ingredients,
        header_steps,
    )
    header_export_filename = (header_title or "recipe").strip().replace(" ", "_") + ".md"

    effective_github_recipe_id = github_recipe_id
    if effective_github_recipe_id is None:
        value = st.session_state.get("last_saved_recipe_id")
        if isinstance(value, int):
            effective_github_recipe_id = value

    header_cols_spec = [8, 1]
    if show_github_export:
        header_cols_spec.append(1)
    if not read_only:
        header_cols_spec.append(1)
    header_cols = st.columns(header_cols_spec)

    with header_cols[0]:
        if header_text:
            st.subheader(header_text)

    with header_cols[1]:
        st.markdown('<div class="rb-icon-col">', unsafe_allow_html=True)
        st.download_button(
            "Експорт .md",
            data=header_markdown_export.encode("utf-8"),
            file_name=header_export_filename,
            mime="text/markdown",
            use_container_width=True,
            help="Експортувати .md",
            key="rb_export_md_icon_read" if read_only else "rb_export_md_icon",
        )
        st.markdown("</div>", unsafe_allow_html=True)

    next_col_idx = 2
    if show_github_export:
        with header_cols[next_col_idx]:
            st.markdown('<div class="rb-icon-col">', unsafe_allow_html=True)
            clicked = st.button(
                "Експорт у GitHub Issue",
                key=github_button_key,
                use_container_width=True,
                type="secondary",
                disabled=effective_github_recipe_id is None,
            )
            st.markdown("</div>", unsafe_allow_html=True)
            if clicked and effective_github_recipe_id is not None:
                _export_recipe_to_issue(service, int(effective_github_recipe_id))
        next_col_idx += 1

    if not read_only:
        with header_cols[next_col_idx]:
            st.markdown('<div class="rb-icon-col">', unsafe_allow_html=True)
            uploaded_md = st.file_uploader(
                "Імпортувати .md",
                type=["md"],
                key="rb_import_md_uploader",
                label_visibility="collapsed",
                help="Імпортувати .md",
            )
            st.markdown("</div>", unsafe_allow_html=True)
            if uploaded_md is not None:
                try:
                    imported_text = uploaded_md.getvalue().decode("utf-8")
                    _apply_recipe_markdown_to_form(imported_text)
                    st.success("Рецепт імпортовано у форму.")
                    st.session_state["rb_import_md_uploader"] = None
                    st.rerun()
                except Exception as exc:
                    st.error(f"Не вдалося імпортувати .md: {exc}")

        st.caption(f"Ліміт запусків у сесії: {MAX_TEAM_RUNS}")

    if isinstance(report_json_override, dict):
        report_json = report_json_override
    else:
        last_team = st.session_state.get("last_team") or {}
        report_json = last_team.get("report_json") if isinstance(last_team, dict) else None
    translations: list[dict[str, Any]] = []
    if isinstance(report_json, dict):
        raw_translations = report_json.get("translations")
        if isinstance(raw_translations, dict):
            value = raw_translations.get("recipes") or []
            if isinstance(value, list):
                translations = [item for item in value if isinstance(item, dict)]
        elif isinstance(raw_translations, list):
            translations = [item for item in raw_translations if isinstance(item, dict)]

    language_payloads: dict[str, dict[str, Any]] = {}
    draft_payload = (report_json or {}).get("draft") if isinstance(report_json, dict) else None
    if isinstance(draft_payload, dict):
        language_payloads["uk"] = {
            "title": draft_payload.get("title"),
            "description": draft_payload.get("description"),
            "cooking_time_minutes": draft_payload.get("cooking_time_minutes"),
            "ingredients": draft_payload.get("ingredients") or [],
            "steps": draft_payload.get("steps") or [],
        }
    for item in translations:
        code = str(item.get("language") or "").strip().lower()
        if code:
            language_payloads[code] = item

    language_codes = ["uk"] if "uk" in language_payloads else []
    for code in sorted(language_payloads.keys()):
        if code not in language_codes:
            language_codes.append(code)

    if language_codes:
        st.caption("Мова форми")
        current_language = str(st.session_state.get("rb_form_language") or "uk").lower()
        if current_language not in language_codes:
            current_language = language_codes[0]
            st.session_state["rb_form_language"] = current_language

        language_cols = st.columns(len(language_codes))
        for index, code in enumerate(language_codes):
            button_type = "primary" if code == current_language else "secondary"
            if language_cols[index].button(
                code.upper(),
                key=f"rb_lang_tab_{code}",
                use_container_width=True,
                type=button_type,
            ):
                st.session_state["rb_form_language"] = code
                payload = language_payloads.get(code)
                if isinstance(payload, dict):
                    if code == "uk":
                        _apply_draft_to_form(payload)
                    else:
                        _apply_translation_to_form(payload)
                st.rerun()

    team_limit_reached = st.session_state["team_runs"] >= MAX_TEAM_RUNS

    if show_basil:
        left, right = st.columns([2.2, 1.2], gap="large")
    else:
        left = st.container()
        right = None

    with left:
        st.markdown('<div class="rb-card">', unsafe_allow_html=True)
        st.markdown('<div class="rb-title">Назва рецепта</div>', unsafe_allow_html=True)
        st.text_input(
            "Назва",
            placeholder="Наприклад: Омлет із зеленню",
            label_visibility="collapsed",
            key="rb_title",
            disabled=read_only,
        )
        st.text_area(
            "Опис",
            height=130,
            placeholder="Чим особлива ця страва? Смак, текстура, коли її готувати...",
            label_visibility="collapsed",
            key="rb_brief",
            disabled=read_only,
        )
        st.number_input(
            "Час приготування (хв)",
            min_value=1,
            value=30,
            step=1,
            key="rb_cooking_time",
            disabled=read_only,
        )
        st.markdown("</div>", unsafe_allow_html=True)

    generate_from_ai = False
    stop_generation = False
    if show_basil and right is not None:
        with right:
            st.markdown('<div class="rb-card">', unsafe_allow_html=True)
            st.markdown('<div class="rb-panel-title">Basil</div>', unsafe_allow_html=True)
            st.markdown(
                '<div class="rb-muted">Введіть запит у чат і ШІ згенерує рецепт. Чернетка автоматично заповнить форму.</div>',
                unsafe_allow_html=True,
            )
            st.text_area(
                "AI prompt",
                placeholder="Наприклад: Сніданок з 3 яєць, трохи молока, чедер, зелена цибуля, 4 хв під кришкою",
                height=120,
                label_visibility="collapsed",
                key="rb_ai_prompt",
            )
            gen_col, stop_col = st.columns([3, 2])
            generate_from_ai = gen_col.button(
                "Згенерувати рецепт",
                use_container_width=True,
                type="primary",
                disabled=team_limit_reached,
            )
            stop_generation = stop_col.button("Зупинити", use_container_width=True)
            last_team_run_id = str((st.session_state.get("last_team") or {}).get("run_id") or "").strip()
            _render_run_rating_controls(
                service,
                run_id=last_team_run_id,
                key_prefix="team_generation_rate",
                prompt_text="Як ви оцінюєте генерацію рецепта?",
            )
            st.markdown("</div>", unsafe_allow_html=True)

    if show_basil and stop_generation:
        st.session_state["rb_cancel_requested"] = True
        st.info("Запит на зупинку прийнято.")

    if show_basil and generate_from_ai:
        prompt = str(st.session_state.get("rb_ai_prompt") or "").strip()
        if not prompt:
            st.warning("Введіть запит для генерації рецепта.")
        else:
            st.session_state["rb_cancel_requested"] = False
            st.session_state["last_generation_events"] = []
            status = st.status("ШІ готує чернетку рецепта", expanded=True)
            generation_step = 0

            def on_generation_event(event: dict[str, Any]) -> None:
                nonlocal generation_step
                if st.session_state.get("rb_cancel_requested"):
                    raise RuntimeError("Генерацію зупинено користувачем.")

                label = str(event.get("label") or event.get("node") or "Крок")
                text = str(event.get("text") or "").strip()
                generation_step += 1
                status.update(label=f"Генерація: крок {generation_step} - {label}", state="running")
                status.write(f"{generation_step}. {label}" + (f" ({text})" if text else ""))

            try:
                result: TeamResult = service.run_team(_build_ai_prompt_request(prompt), on_event=on_generation_event)
                st.session_state["team_runs"] += 1
                st.session_state["last_team"] = {
                    "run_id": result.run_id,
                    "report_md": result.report_md,
                    "report_json": result.report_json,
                    "trace": result.trace,
                    "llm_trace": result.llm_trace,
                    "kb_context": result.kb_context,
                }
                draft = (result.report_json or {}).get("draft") or {}
                if draft:
                    generation_step += 1
                    status.write(f"{generation_step}. Чернетка готова і підставляється у форму")
                    st.session_state["rb_pending_draft"] = draft
                    st.session_state["rb_form_language"] = "uk"
                    status.update(label="Чернетку згенеровано", state="complete")
                    st.success("Рецепт згенеровано та підставлено у форму.")
                    st.rerun()
                else:
                    status.update(label="Чернетку не знайдено", state="error")
                    st.warning("ШІ не повернув draft рецепта. Спробуйте уточнити запит.")
            except Exception as exc:
                if _redirect_to_login_if_unauthorized(exc):
                    return
                status.update(label="Помилка", state="error")
                st.error(f"Помилка запуску: {exc}")

    st.markdown('<div class="rb-card">', unsafe_allow_html=True)
    st.markdown("### Інгредієнти")
    st.caption("По одному інгредієнту в рядку.")
    ingredient_options: list[str] = []
    try:
        ingredient_options = [str(item.get("name") or "").strip() for item in service.list_ingredients_catalog()]
        ingredient_options = [item for item in ingredient_options if item]
    except Exception:
        ingredient_options = []

    if ingredient_options and not read_only:
        selected_ingredient = st.selectbox(
            "Додати інгредієнт із каталогу",
            options=[""] + ingredient_options,
            key="rb_selected_ingredient",
            format_func=lambda value: value if value else "Оберіть інгредієнт",
        )
        if st.button("Додати інгредієнт", key="rb_add_ingredient") and selected_ingredient:
            existing_lines = [line.strip() for line in str(st.session_state.get("rb_ingredients_input") or "").splitlines() if line.strip()]
            normalized = {line.lstrip("-").strip().split(":", 1)[0].strip().lower() for line in existing_lines}
            ingredient_name = selected_ingredient.strip()
            if ingredient_name.lower() in normalized:
                st.info("Інгредієнт уже є у списку.")
            else:
                existing_lines.append(f"- {ingredient_name}")
                st.session_state["rb_ingredients_input"] = "\n".join(existing_lines)
                st.rerun()

    ingredients_input = st.text_area(
        "Інгредієнти",
        height=140,
        placeholder="Наприклад:\n- Куряче філе\n- Кабачок\n- Вершки",
        label_visibility="collapsed",
        key="rb_ingredients_input",
        disabled=read_only,
    )
    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown('<div class="rb-card">', unsafe_allow_html=True)
    st.markdown("### Кроки")
    st.caption("По одному кроку в рядку.")
    steps_input = st.text_area(
        "Кроки",
        height=170,
        placeholder="Наприклад:\n1. Наріжте овочі\n2. Обсмажте філе\n3. Додайте вершки та тушкуйте 10 хв",
        label_visibility="collapsed",
        key="rb_steps_input",
        disabled=read_only,
    )
    st.markdown("</div>", unsafe_allow_html=True)

    if show_actions and not read_only:
        clear_col, publish_col = st.columns([1, 1])
        if clear_col.button("Скасувати", use_container_width=True):
            st.session_state.pop("last_team", None)
            st.rerun()

        if publish_col.button("Опублікувати рецепт", type="primary", use_container_width=True, disabled=team_limit_reached):
            ingredients = _parse_ingredients_input(ingredients_input)
            steps = _parse_steps_input(steps_input)
            recipe_payload = {
                "title": str(st.session_state.get("rb_title") or ""),
                "description": str(st.session_state.get("rb_brief") or ""),
                "cooking_time_minutes": int(st.session_state.get("rb_cooking_time") or 30),
                "ingredients": ingredients,
                "steps": [item.get("title", "") for item in steps if str(item.get("title") or "").strip()],
            }
            status = st.status("Перевірка рецепта", expanded=True)
            publish_step = 0

            def push_publish_step(label: str, details: str = "") -> None:
                nonlocal publish_step
                publish_step += 1
                status.update(label=f"Публікація: крок {publish_step} - {label}", state="running")
                status.write(f"{publish_step}. {label}" + (f" ({details})" if details else ""))

            try:
                push_publish_step("Підготовка payload", "Формуємо рецепт для перевірки")

                push_publish_step("Серверна валідація", "Виконуємо review_recipe")
                last_team = st.session_state.get("last_team") or {}
                source_run_id = last_team.get("run_id") if isinstance(last_team, dict) else None
                report_json = last_team.get("report_json") if isinstance(last_team, dict) else None
                save_result = service.review_and_save_recipe_to_db(
                    recipe=recipe_payload,
                    source_run_id=source_run_id,
                    report_json=report_json if isinstance(report_json, dict) else None,
                )

                review = save_result.get("review")
                review_issues = []
                if isinstance(review, dict):
                    review_issues = [str(item) for item in (review.get("issues") or [])]
                elif review is not None and getattr(review, "issues", None):
                    review_issues = [str(item) for item in review.issues]

                if review_issues:
                    push_publish_step("Валідація не пройдена", "Є зауваження до рецепта")
                    status.update(label="Публікацію зупинено", state="error")
                    st.warning("Рецепт потребує виправлень перед публікацією:")
                    for issue in review_issues:
                        st.write(f"- {issue}")
                else:
                    push_publish_step("Збереження в SQLite")
                    if save_result.get("saved"):
                        recipe_id_value = save_result.get("recipe_id")
                        if recipe_id_value is not None:
                            try:
                                st.session_state["last_saved_recipe_id"] = int(recipe_id_value)
                            except (TypeError, ValueError):
                                pass
                        publish_step += 1
                        status.write(f"{publish_step}. Публікацію завершено успішно")
                        status.update(label="Рецепт збережено в SQLite", state="complete")
                        st.success(f"Рецепт збережено. Recipe ID: {save_result.get('recipe_id')}")
                    else:
                        status.update(label="Перевірка рецепта: помилка збереження", state="error")
                        st.warning(str(save_result.get("message") or "Не вдалося зберегти рецепт."))
            except Exception as exc:
                if _redirect_to_login_if_unauthorized(exc):
                    return
                status.update(label="Помилка", state="error")
                st.error(f"Помилка запуску: {exc}")

    if show_basil and team_limit_reached:
        st.warning("Досягнуто ліміт запусків у поточній сесії.")


def tab_save_note(service: ApiService) -> None:
    if not _is_admin():
        st.warning("Цей розділ доступний тільки адміну.")
        return

    st.subheader("Збереження факту в базу знань (тільки адмін)")
    note_title = st.text_input("Назва нотатки", placeholder="Наприклад: Як створити рецепт у цьому застосунку")
    note_fact = st.text_area(
        "Факт",
        height=120,
        placeholder="Ви можете самі створити рецепт або скористатися допомогою ШІ, натиснувши \"Згенерувати рецепт\"",
    )
    note_source = st.text_input("Джерело (опціонально)", placeholder="Посилання, документ, коментар")

    last_team = st.session_state.get("last_team")
    related_run_id = (last_team or {}).get("run_id") if isinstance(last_team, dict) else None
    if related_run_id:
        st.caption(f"Буде прив'язано до запуску: {related_run_id}")

    can_save_note = bool(note_title.strip() and note_fact.strip())
    save_clicked = st.button("Зберегти факт у базу знань", disabled=not can_save_note)

    if save_clicked:
        try:
            saved = service.save_note(
                title=note_title,
                fact_text=note_fact,
                source=note_source,
                related_run_id=related_run_id,
            )
            st.session_state["last_save"] = saved
            st.success(f"Збережено: {saved['note_path']}")
        except Exception as exc:
            if _redirect_to_login_if_unauthorized(exc):
                return
            st.error(f"Не вдалося зберегти: {exc}")


def tab_history(service: ApiService) -> None:
    st.subheader("Історія і метрики")
    try:
        history = service.history(limit=200)
    except Exception as exc:
        if _redirect_to_login_if_unauthorized(exc):
            return
        st.error(f"Не вдалося завантажити історію: {exc}")
        return
    metrics = history["metrics"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Запусків", metrics.get("total_runs", 0))
    c2.metric("Сер. час, с", metrics.get("avg_seconds", 0.0))
    c3.metric("Позитивні оцінки", f"{metrics.get('positive_share', 0.0) * 100:.1f}%")

    rows = []
    for record in history["runs"]:
        rating_icon = ""
        if record.rating == 1:
            rating_icon = "👍"
        elif record.rating == 0:
            rating_icon = "👎"
        rows.append(
            {
                "id": record.id,
                "kind": record.kind,
                "created": record.created,
                "seconds": record.seconds,
                "llm_calls": record.llm_calls,
                "tokens": record.tokens,
                "rating": rating_icon,
            }
        )

    if rows:
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True)
        st.download_button(
            label="Експортувати журнал CSV",
            data=df.to_csv(index=False).encode("utf-8"),
            file_name="workbench-history.csv",
            mime="text/csv",
        )


def tab_recipes(service: ApiService) -> None:
    st.subheader("Усі рецепти")
    records = service.list_saved_recipes(limit=500)
    if not records:
        st.info("У базі ще немає збережених рецептів.")
        return

    for record in records:
        st.markdown(
            (
                '<div class="recipe-list-card">'
                '<div class="recipe-list-head">'
                f'<div class="recipe-list-title">#{record.id} {record.title}</div>'
                f'<span class="recipe-list-status">{record.review_status}</span>'
                '</div>'
                '<div class="recipe-list-meta">'
                f"<strong>Автор:</strong> {record.created_by_user_name} | "
                f"<strong>Час:</strong> {record.cooking_time_minutes} хв | "
                f"<strong>Інгредієнтів:</strong> {len(record.ingredients)} | "
                f"<strong>Кроків:</strong> {len(record.steps)}"
                "</div>"
            ),
            unsafe_allow_html=True,
        )
        meta_col, action_col = st.columns([4, 1])
        with meta_col:
            st.write(f"Створено: {_format_simple_date(record.created)}")
        with action_col:
            if st.button("Переглянути", key=f"open_recipe_{record.id}", use_container_width=True):
                st.session_state["selected_recipe_id"] = int(record.id)
                _set_page("Перегляд рецепту")
                st.rerun()
        st.markdown("</div>", unsafe_allow_html=True)


def tab_recipe_view(service: ApiService) -> None:
    recipe_id = st.session_state.get("selected_recipe_id")
    if not isinstance(recipe_id, int):
        st.info("Оберіть рецепт у списку.")
        if st.button("Повернутися до списку"):
            _set_page("Рецепти")
            st.rerun()
        return

    selected = service.get_saved_recipe(recipe_id)
    if selected is None:
        st.warning("Рецепт не знайдено.")
        if st.button("Повернутися до списку", key="back_missing_recipe"):
            _set_page("Рецепти")
            st.rerun()
        return

    top_left, top_right = st.columns([6, 1])
    with top_left:
        st.subheader(f"Рецепт #{selected.id}: {selected.title}")
    with top_right:
        if st.button("Назад", use_container_width=True):
            _set_page("Рецепти")
            st.rerun()

    st.caption(
        f"Автор: {selected.created_by_user_name} | Час: {selected.cooking_time_minutes} хв | "
        f"Статус: {selected.review_status}"
    )

    view_draft = {
        "title": selected.title,
        "description": str((selected.report_json or {}).get("draft", {}).get("description") or "").strip(),
        "cooking_time_minutes": selected.cooking_time_minutes,
        "ingredients": selected.ingredients,
        "steps": selected.steps,
    }

    view_report_json = dict(selected.report_json or {})
    view_report_json["draft"] = view_draft
    view_report_json["translations"] = {"recipes": list(selected.translations or [])}

    initialized_id = st.session_state.get("recipe_view_initialized_id")
    if initialized_id != selected.id:
        _apply_draft_to_form(view_draft)
        st.session_state["rb_form_language"] = "uk"
        st.session_state["recipe_view_initialized_id"] = selected.id

    tab_team(
        service,
        read_only=True,
        show_basil=False,
        show_actions=False,
        header_text=None,
        show_github_export=True,
        github_recipe_id=selected.id,
        github_button_key=f"rb_export_issue_view_{selected.id}",
        report_json_override=view_report_json,
    )


def main() -> None:
    st.set_page_config(page_title="Lab04 Workbench", layout="wide")
    _ensure_state()
    _render_global_theme_css()
    service = get_service()
    _restore_auth_from_local_storage(service)

    if st.session_state.get("clear_local_storage_token"):
        _clear_token_from_local_storage()
        st.session_state["clear_local_storage_token"] = False

    _render_header()

    main_pages = [
        "База знань",
        "Створення рецепту (команда агентів)",
        "Рецепти",
        "Історія і метрики",
    ]
    if _is_admin():
        main_pages.insert(2, "Збереження факту")

    current_page = str(st.session_state.get("current_page") or "База знань")

    auth_pages = ["Вийти"] if _is_authenticated() else ["Логін", "Реєстрація"]
    pages = list(main_pages) + auth_pages
    if current_page == "Перегляд рецепту":
        pages.append("Перегляд рецепту")

    if current_page not in pages:
        current_page = pages[0]
        _set_page(current_page)

    nav_cols = st.columns(len(pages))
    for index, page_name in enumerate(pages):
        button_type = "primary" if page_name == current_page else "secondary"
        if nav_cols[index].button(
            page_name,
            key=f"nav_btn_{index}_{page_name}",
            use_container_width=True,
            type=button_type,
        ):
            if page_name == "Вийти":
                st.session_state["auth_user"] = None
                st.session_state["auth_token"] = ""
                st.session_state["clear_local_storage_token"] = True
                st.session_state["auth_notice"] = "Ви вийшли із системи."
                _set_page("Логін")
            else:
                _set_page(page_name)
            st.rerun()

    if current_page == "Створення рецепту (команда агентів)" and not _is_authenticated():
        st.session_state["auth_notice"] = "Щоб перейти до створення рецепту, увійдіть у систему або зареєструйтеся."
        _set_page("Логін")
        st.rerun()

    if current_page == "Збереження факту" and not _is_admin():
        _set_page("База знань")
        st.rerun()

    if current_page == "Перегляд рецепту" and not st.session_state.get("selected_recipe_id"):
        _set_page("Рецепти")
        st.rerun()

    if current_page == "База знань":
        tab_kb(service)
    elif current_page == "Логін":
        tab_login(service)
    elif current_page == "Реєстрація":
        tab_register(service)
    elif current_page == "Створення рецепту (команда агентів)":
        tab_team(service, show_github_export=True)
    elif current_page == "Збереження факту":
        tab_save_note(service)
    elif current_page == "Рецепти":
        tab_recipes(service)
    elif current_page == "Перегляд рецепту":
        tab_recipe_view(service)
    elif current_page == "Історія і метрики":
        tab_history(service)


if __name__ == "__main__":
    main()
