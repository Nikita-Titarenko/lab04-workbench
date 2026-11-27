"""Synchronous runner wrapper for ADK agents/workflows with event tracing."""

from __future__ import annotations

import asyncio
import time
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from google.adk import Workflow
from google.adk.runners import InMemoryRunner
from google.genai import types

OnEvent = Callable[[dict[str, Any]], None]

NODE_LABELS = {
    "recipe_drafter": "Чернетка рецепта",
    "ingredient_matcher": "Зіставлення інгредієнтів",
    "quality_reviewer": "Перевірка якості",
    "translator": "Переклад",
    "chief_editor": "Головний редактор",
    "validate_input": "Валідація запиту",
    "retrieve_context": "Контекст із бази знань",
    "decision_node": "Рішення маршруту",
    "build_report": "Фінальний звіт",
}


@dataclass
class RunResult:
    state: dict[str, Any]
    trace: list[dict[str, Any]]
    final_text: str
    tool_outputs: list[str] = field(default_factory=list)
    llm_calls: dict[str, int] = field(default_factory=dict)
    tokens: int = 0
    seconds: float = 0.0
    llm_trace: list[dict[str, Any]] = field(default_factory=list)


def _event_text(parts: list[Any]) -> str:
    return "".join(getattr(part, "text", "") or "" for part in parts)


async def run_agent_async(
    agent: Any,
    text: str,
    on_event: OnEvent | None = None,
    app_name: str = "workbench",
    user_id: str = "user",
) -> RunResult:
    runner = InMemoryRunner(agent=agent, app_name=app_name)
    session = await runner.session_service.create_session(app_name=app_name, user_id=user_id)

    trace: list[dict[str, Any]] = []
    llm_trace: list[dict[str, Any]] = []
    tool_outputs: list[str] = []
    calls: dict[str, int] = defaultdict(int)
    tokens = 0
    llm_call_index = 0
    final_text = ""
    started = time.perf_counter()
    message = types.Content(role="user", parts=[types.Part(text=text)])

    async for event in runner.run_async(user_id=user_id, session_id=session.id, new_message=message):
        parts = list(getattr(getattr(event, "content", None), "parts", None) or [])
        event_text = _event_text(parts)

        for part in parts:
            function_response = getattr(part, "function_response", None)
            response = getattr(function_response, "response", None)
            if isinstance(response, dict) and "result" in response:
                tool_outputs.append(str(response.get("result", "")))

        from_model = bool(event_text) and getattr(event, "author", "") != "user" and not (
            isinstance(agent, Workflow) and getattr(event, "author", "") == getattr(agent, "name", "")
        )
        usage = getattr(event, "usage_metadata", None)
        is_llm_event = usage is not None or from_model
        if is_llm_event:
            calls[getattr(event, "author", "unknown")] += 1
        if usage is not None:
            tokens += int(getattr(usage, "total_token_count", 0) or 0)

        if event_text:
            final_text = event_text

        raw_node = ""
        node_info = getattr(event, "node_info", None)
        if node_info is not None:
            raw_node = str(getattr(node_info, "path", "") or "").split("/")[-1]

        record = {
            "t": round(time.perf_counter() - started, 2),
            "author": getattr(event, "author", "unknown"),
            "node": raw_node,
            "label": NODE_LABELS.get(raw_node, raw_node),
            "route": getattr(getattr(event, "actions", None), "route", None),
            "kind": "llm" if is_llm_event else "event",
            "text": event_text[:300],
        }

        if is_llm_event:
            llm_call_index += 1
            call_tokens = int(getattr(usage, "total_token_count", 0) or 0) if usage is not None else 0
            input_tokens = int(getattr(usage, "prompt_token_count", 0) or 0) if usage is not None else 0
            output_tokens = int(getattr(usage, "candidates_token_count", 0) or 0) if usage is not None else 0
            llm_record = {
                "call_id": llm_call_index,
                "t": record["t"],
                "event_id": str(getattr(event, "id", "") or ""),
                "author": record["author"],
                "node": raw_node,
                "label": record["label"],
                "route": record["route"],
                "tokens": call_tokens,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "text": record["text"],
            }
            llm_trace.append(llm_record)
            record["llm_call_id"] = llm_call_index
            record["tokens"] = call_tokens

        trace.append(record)
        if on_event:
            on_event(record)

    session = await runner.session_service.get_session(app_name=app_name, user_id=user_id, session_id=session.id)
    return RunResult(
        state=dict(getattr(session, "state", {}) or {}),
        trace=trace,
        llm_trace=llm_trace,
        final_text=final_text,
        tool_outputs=tool_outputs,
        llm_calls=dict(calls),
        tokens=tokens,
        seconds=round(time.perf_counter() - started, 2),
    )


def run_agent(agent: Any, text: str, on_event: OnEvent | None = None) -> RunResult:
    """Synchronous wrapper for Streamlit usage."""
    return asyncio.run(run_agent_async(agent=agent, text=text, on_event=on_event))
