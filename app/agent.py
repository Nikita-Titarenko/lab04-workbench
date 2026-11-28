"""Main ADK graph workflow for recipe team with knowledge-base context."""

import os
from collections.abc import Callable

from google.adk import Context
from google.adk import Workflow
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.models.base_llm import BaseLlm
from google.genai import types

from .agents import build_agents
from .nodes import (
    apply_ingredient_match_db,
    build_report,
    decision_node,
    reject,
    translation_gate,
    validate_draft_format,
    validate_input,
    validate_publish_input,
)

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash")
KbSearch = Callable[[str], str]


def build_workflow(model: BaseLlm | str, kb_search: KbSearch | None = None) -> Workflow:
    agents = build_agents(model)

    def retrieve_context(ctx: Context, node_input):
        request = ctx.state.get("request", "")
        ctx.state["kb_context"] = (
            kb_search(request) if kb_search else "NOT_FOUND: no knowledge base"
        )
        return node_input

    return Workflow(
        name="recipe_team",
        max_concurrency=3,
        edges=[
            ("START", validate_input),
            (validate_input, {"ok": retrieve_context, "reject": reject}),
            (retrieve_context, agents["recipe_drafter"]),
            (agents["recipe_drafter"], validate_draft_format),
            (validate_draft_format, {"ok": agents["ingredient_matcher"], "invalid": agents["recipe_drafter"]}),
            (agents["ingredient_matcher"], apply_ingredient_match_db),
            (apply_ingredient_match_db, {"ok": agents["quality_reviewer"], "invalid": agents["recipe_drafter"]}),
            (agents["quality_reviewer"], agents["translator"], agents["chief_editor"], decision_node),
            (decision_node, {"revise": agents["recipe_drafter"], "done": build_report}),
        ],
    )


def build_publish_workflow(model: BaseLlm | str, kb_search: KbSearch | None = None) -> Workflow:
    """Publish-time validation workflow: same core pipeline, without recipe_drafter loop."""
    agents = build_agents(model)

    def retrieve_context(ctx: Context, node_input):
        request = ctx.state.get("request", "")
        ctx.state["kb_context"] = (
            kb_search(request) if kb_search else "NOT_FOUND: no knowledge base"
        )
        return node_input

    return Workflow(
        name="recipe_publish_review",
        max_concurrency=3,
        edges=[
            ("START", validate_publish_input),
            (validate_publish_input, {"ok": retrieve_context, "reject": reject}),
            (retrieve_context, agents["ingredient_matcher"]),
            (agents["ingredient_matcher"], apply_ingredient_match_db),
            (apply_ingredient_match_db, {"ok": agents["quality_reviewer"], "invalid": build_report}),
            (agents["quality_reviewer"], translation_gate),
            (translation_gate, {"translate": agents["translator"], "skip": agents["chief_editor"]}),
            (agents["translator"], agents["chief_editor"]),
            (agents["chief_editor"], decision_node),
            (decision_node, {"revise": build_report, "done": build_report}),
        ],
    )


root_agent = build_workflow(
    Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=3))
)

app = App(root_agent=root_agent, name="app")
