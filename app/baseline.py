"""Single-agent baseline for experiment comparison."""

from google.adk import Agent
from google.adk.models.base_llm import BaseLlm

from .agents import LANGUAGE
from .nodes import MIN_STEP_CHARS, MIN_STEPS
from .schemas import SoloResult


def build_solo_agent(model: BaseLlm | str) -> Agent:
    return Agent(
        name="solo",
        model=model,
        description="Does drafting, all reviews, and final decision in one call.",
        instruction=f"""
You are a complete recipe quality team in one person.
For the user request produce:
1) Recipe draft with title, ingredients, numbered steps, positive cooking_time_minutes;
2) Ingredient matching result with singular canonical names and optional parent ingredient;
3) One combined quality report (safety, realism, structure);
4) Final editor decision with route done/revise and notes;
5) Translations list for languages: uk, en, pl, de.
For recipe draft formatting enforce:
- At least {MIN_STEPS} preparation steps.
- Each preparation step must contain at least {MIN_STEP_CHARS} characters.
Keep output aligned with schema.
{LANGUAGE}
""",
        output_schema=SoloResult,
        output_key="solo",
    )
