"""Data contracts between recipe-team agents."""

from typing import Literal

from pydantic import BaseModel, Field


class Ingredient(BaseModel):
    id: int | None = Field(default=None, description="Ingredient id or null before DB matching")
    name: str = Field(description="Ingredient name")
    quantity: float = Field(ge=0.001, description="Positive quantity")
    unit: str = Field(description="Measurement unit, for example г, мл, шт")
    type: str = Field(description="Ingredient type, for example main, liquid, spice, garnish")
    parent_id: int | None = Field(default=None, description="Parent ingredient id or null")


class RecipeDraft(BaseModel):
    title: str = Field(description="Short recipe name")
    description: str = Field(description="Short dish description for recipe card")
    ingredients: list[Ingredient] = Field(
        default_factory=list,
        description="Ingredients with quantities and units. May be empty before matcher enrichment.",
    )
    steps: list[str] = Field(description="Numbered preparation steps")
    cooking_time_minutes: int = Field(ge=1, description="Total cooking time in minutes")


class QualityIssue(BaseModel):
    severity: Literal["low", "medium", "high"]
    category: Literal["safety", "realism", "structure"]
    message: str


class QualityReport(BaseModel):
    verdict: Literal["good", "needs_revision"]
    issues: list[QualityIssue] = Field(
        description="Combined safety, realism, and structure issues"
    )


class IngredientDbItem(BaseModel):
    id: int
    name: str = Field(description="Ingredient name in singular form")
    parent_id: int | None = Field(default=None, description="Parent id or null")


class IngredientMatchSuggestion(BaseModel):
    source_name: str = Field(description="Ingredient name inferred from draft text/steps")
    canonical_name: str = Field(description="Singular canonical name")
    quantity: float = Field(ge=0.001, description="Estimated positive quantity")
    unit: str = Field(description="Measurement unit, for example г, мл, шт")
    type: str = Field(description="Ingredient type, for example main, liquid, spice, garnish")
    parent_name: str | None = Field(
        default=None,
        description="Optional parent name in singular form. One nesting level only.",
    )


class IngredientMatchResult(BaseModel):
    matched: list[IngredientDbItem] = Field(
        description="Final ingredient entities matched or created in DB"
    )
    suggestions: list[IngredientMatchSuggestion] = Field(
        description="Mapping suggestions from draft ingredients"
    )


class TranslatedRecipe(BaseModel):
    language: str = Field(description="Language code from allowed list")
    title: str
    description: str = Field(default="", description="Translated recipe description")
    ingredients: list[Ingredient]
    steps: list[str]


class TranslationResult(BaseModel):
    recipes: list[TranslatedRecipe] = Field(
        description="Translated recipes for languages from allowed list"
    )


class EditorDecision(BaseModel):
    route: str = Field(description="Expected route is done or revise; deterministic node validates values")
    approved: bool = Field(description="True if recipe can be published")
    revision_notes: list[str] = Field(description="Concrete revision instructions for recipe drafter")


class SoloResult(BaseModel):
    draft: RecipeDraft
    ingredient_match: IngredientMatchResult
    quality_report: QualityReport
    decision_raw: EditorDecision
    translations: TranslationResult
