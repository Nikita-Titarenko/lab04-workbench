"""Collaborative workflow variant with a coordinator and experts."""

from google.adk import Agent
from google.adk.models.base_llm import BaseLlm

from .agents import ALLOWED_TRANSLATION_LANGUAGES, LANGUAGE


def build_coordinator(model: BaseLlm | str) -> Agent:
    def expert(name: str, description: str, instruction: str, output_key: str) -> Agent:
        return Agent(
            name=name,
            model=model,
            description=description,
            mode="single_turn",
            instruction=f"{instruction}\n{LANGUAGE}",
            output_key=output_key,
            disallow_transfer_to_parent=True,
            disallow_transfer_to_peers=True,
        )

    experts = [
        expert(
            "recipe_drafter_expert",
            "Drafts or revises recipe structure and cooking steps.",
            "You are a culinary recipe writer. Return concise, practical recipe guidance with numbered steps.",
            "coord_recipe_draft",
        ),
        expert(
            "ingredient_matcher_expert",
            "Matches ingredient names to canonical singular forms and parent-child hierarchy.",
            "You are an ingredient matching specialist. Prefer singular names and enforce one-level parent-child hierarchy.",
            "coord_ingredient_match",
        ),
        expert(
            "quality_reviewer_expert",
            "Reviews safety, realism, and structure quality.",
            "You are a senior recipe quality reviewer. Report issues by categories safety, realism, structure.",
            "coord_quality_report",
        ),
        expert(
            "translator_expert",
            "Translates recipe to the allowed languages.",
            "You are a recipe translator. Translate only into these language codes: "
            + ", ".join(ALLOWED_TRANSLATION_LANGUAGES)
            + ".",
            "coord_translations",
        ),
        expert(
            "chief_editor_expert",
            "Produces final approve/revise decision with concise notes.",
            "You are a chief editor. Return done/revise decision and concrete revision notes.",
            "coord_editor_decision",
        ),
    ]

    return Agent(
        name="coordinator",
        model=model,
        instruction=f"""
You coordinate this pipeline using sub-agents:
1) recipe_drafter_expert
2) ingredient_matcher_expert
3) quality_reviewer_expert
4) translator_expert
5) chief_editor_expert
Rules:
- Call each expert at most once.
- Never call the same expert twice.
- You must always call recipe_drafter_expert, ingredient_matcher_expert, and translator_expert for recipe requests.
- Call quality_reviewer_expert only when there is a clear reason (e.g., safety, realism, or structure risk).
- Call chief_editor_expert only when there is a clear reason to make or verify a final done/revise decision.
- Prefer a minimal pass: mandatory experts first, optional experts only if justified.
- If one expert returns weak or partial output, continue with available outputs and finish.
- After chief_editor_expert response, do not call any expert again.
In your final answer include: draft summary, ingredient mapping summary, quality findings,
translations summary, and final editor decision.
Do not invent expert answers yourself.
{LANGUAGE}
""",
        sub_agents=experts,
    )
