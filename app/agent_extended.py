"""Advanced workflow variant: knowledge researcher + mid-process human checkpoint."""

import os
from collections.abc import AsyncGenerator

from google.adk import Context, Event, Workflow
from google.adk.apps import App
from google.adk.events import RequestInput
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.adk.workflow import node
from google.genai import types
from pydantic import BaseModel

from .agents import build_agents
from .knowledge import build_researcher
from .nodes import (
    apply_ingredient_match_db,
    build_report,
    decision_node,
    reject,
    validate_draft_format,
    validate_input,
)

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")


class HumanDecision(BaseModel):
    """Moderator decision for draft review."""

    approved: bool | None = None
    feedback: str | None = None


def _extract_human_feedback(response) -> tuple[bool | None, str | None]:
    if isinstance(response, HumanDecision):
        return response.approved, (response.feedback or "").strip() or None
    if isinstance(response, dict):
        feedback = response.get("feedback")
        if not feedback and isinstance(response.get("message"), str):
            feedback = response.get("message")
        if not feedback and isinstance(response.get("text"), str):
            feedback = response.get("text")

        if "approved" in response:
            approved = response.get("approved")
            return bool(approved) if approved is not None else None, (str(feedback).strip() if feedback else None)

        inner = response.get("result")
        if isinstance(inner, dict):
            inner_feedback = inner.get("feedback")
            if not inner_feedback and isinstance(inner.get("message"), str):
                inner_feedback = inner.get("message")
            if not inner_feedback and isinstance(inner.get("text"), str):
                inner_feedback = inner.get("text")

            if "approved" in inner:
                approved = inner.get("approved")
                return (
                    bool(approved) if approved is not None else None,
                    (str(inner_feedback).strip() if inner_feedback else None),
                )

            if inner_feedback:
                return None, str(inner_feedback).strip()

        if feedback:
            return None, str(feedback).strip()

    return None, None


async def human_approval_checkpoint(ctx: Context, node_input) -> AsyncGenerator[Event | RequestInput, None]:
    """Human checkpoint after each draft.

    Optional state override:
    - human_decision in {approve, revise}
    - human_feedback: optional free-form revision request

    Behavior:
    - always asks human if no override/response is provided;
    - on revise feedback, appends revision note and returns to recipe_drafter;
    - on approval, continues to deterministic validation and next nodes.
    """
    draft = node_input or {}

    # If user already approved in this run, do not ask repeatedly on later loops.
    if bool(ctx.state.get("human_approval_confirmed", False)):
        ctx.state["human_decision_used"] = "approve"
        yield Event(route="continue", output=draft)
        return

    decision = str(ctx.state.get("human_decision", "")).strip().lower()
    override_feedback = str(ctx.state.get("human_feedback", "")).strip()

    if decision in {"approve", "approved", "continue"}:
        ctx.state["human_decision_used"] = "approve"
        ctx.state["human_approval_confirmed"] = True
        yield Event(route="continue", output=draft)
        return

    if decision in {"revise", "reject", "rework"}:
        ctx.state["human_decision_used"] = "revise"
        ctx.state["human_approval_confirmed"] = False
        feedback_text = override_feedback or "Людина попросила доопрацювати чернетку рецепта."
        notes = [
            f"Зворотний зв'язок користувача: {feedback_text}"
        ]
        existing = ctx.state.get("revision_notes") or []
        ctx.state["revision_notes"] = [*existing, *notes]
        yield Event(route="revise", output={"route": "revise", "approved": False, "revision_notes": notes})
        return

    interrupt_id = f"human_approval:{ctx.node_path}"
    approved, feedback = _extract_human_feedback(ctx.resume_inputs.get(interrupt_id))
    if approved is None and not feedback:
        yield RequestInput(
            interrupt_id=interrupt_id,
            message=(
                "Перевірте чернетку рецепта. Якщо все влаштовує, підтвердіть схвалення. "
                "Якщо потрібні зміни, напишіть конкретний фідбек (наприклад: 'зробіть гостріше')."
            ),
            payload=draft,
            response_schema=HumanDecision,
        )
        return

    if approved is True and not feedback:
        ctx.state["human_decision_used"] = "approve"
        ctx.state["human_approval_confirmed"] = True
        yield Event(route="continue", output=draft)
        return

    ctx.state["human_decision_used"] = "revise"
    ctx.state["human_approval_confirmed"] = False
    feedback_text = feedback or "Людина попросила доопрацювати чернетку рецепта."
    notes = [
        f"Зворотний зв'язок користувача: {feedback_text}"
    ]
    existing = ctx.state.get("revision_notes") or []
    ctx.state["revision_notes"] = [*existing, *notes]
    yield Event(route="revise", output={"route": "revise", "approved": False, "revision_notes": notes})
    return


def build_extended_workflow(model: BaseLlm | str) -> Workflow:
    agents = build_agents(model)
    researcher = build_researcher(model)
    checkpoint_node = node(human_approval_checkpoint, rerun_on_resume=True)

    return Workflow(
        name="recipe_team_extended",
        max_concurrency=3,
        edges=[
            ("START", validate_input),
            (validate_input, {"ok": researcher, "reject": reject}),
            (researcher, agents["recipe_drafter"]),
            (agents["recipe_drafter"], checkpoint_node),
            (checkpoint_node, {"continue": validate_draft_format, "revise": agents["recipe_drafter"], "done": build_report}),
            (validate_draft_format, {"ok": agents["ingredient_matcher"], "invalid": agents["recipe_drafter"]}),
            (agents["ingredient_matcher"], apply_ingredient_match_db),
            (apply_ingredient_match_db, {"ok": agents["quality_reviewer"], "invalid": agents["recipe_drafter"]}),
            (agents["quality_reviewer"], agents["translator"]),
            (agents["translator"], agents["chief_editor"], decision_node),
            (decision_node, {"revise": agents["recipe_drafter"], "done": build_report}),
        ],
    )


root_agent = build_extended_workflow(
    Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))
)

app = App(root_agent=root_agent, name="app_extended")
