"""Demo mode app with fake models for tests and presentations."""

from __future__ import annotations

import json
from dataclasses import dataclass

import pandas as pd
import streamlit as st

MAX_TEAM_RUNS = 5


@dataclass
class AskResult:
    run_id: str
    answer: str
    sources: list[str]


@dataclass
class TeamResult:
    run_id: str
    report_json: dict
    report_md: str
    trace: list[dict]
    kb_context: str


class FakeService:
    def __init__(self):
        self._counter = 0

    def ask(self, question: str) -> AskResult:
        self._counter += 1
        return AskResult(
            run_id=f"ask-{self._counter}",
            answer=f"Демо-відповідь на: {question}",
            sources=["ReviewRules#Checks", "TranslationFeatures#Locales"],
        )

    def run_team(self, request: str, on_event=None) -> TeamResult:
        self._counter += 1
        events = [
            {"t": 0.1, "label": "Контекст із бази знань", "text": "retrieve_context"},
            {"t": 0.3, "label": "Чернетка рецепта", "text": "recipe_drafter"},
            {"t": 0.6, "label": "Перевірка якості", "text": "quality_reviewer"},
        ]
        if on_event:
            for event in events:
                on_event(event)

        report_json = {
            "status": "approved",
            "draft": {
                "title": "Демо-рецепт",
                "ingredients": [
                    {"id": 10, "name": "борошно", "quantity": 200, "unit": "г", "type": "main", "parent_id": None},
                    {"id": None, "name": "паприка", "quantity": 2, "unit": "ч. л.", "type": "spice", "parent_id": None},
                ],
            },
            "translations": {
                "recipes": [
                    {
                        "language": "en",
                        "ingredients": [
                            {"name": "flour", "quantity": 200, "unit": "g"},
                            {"name": "paprika", "quantity": 2, "unit": "tsp"},
                        ],
                    }
                ]
            },
        }
        return TeamResult(
            run_id=f"team-{self._counter}",
            report_json=report_json,
            report_md="# Demo report\n\nRecipe ready.",
            trace=events,
            kb_context="<fragment source=\"[[ReviewRules#Checks]]\">...</fragment>",
        )

    def save_recipe(self, run_id: str, reviewer: str, confirmed: bool):
        if not confirmed or not reviewer.strip():
            raise ValueError("Need reviewer and confirmation")
        return {
            "note_path": f"Inbox/{run_id}.md",
            "ingredients_csv_name": "ingredients.csv",
            "ingredients_csv": "id,parentId,name_uk\n1,,борошно\n",
        }

    def history(self, limit: int = 200):
        return {
            "metrics": {"total_runs": 3, "avg_seconds": 1.2, "positive_share": 1.0},
            "runs": [],
        }


@st.cache_resource
def get_service() -> FakeService:
    return FakeService()


def _state() -> None:
    st.session_state.setdefault("chat", [])
    st.session_state.setdefault("team_runs", 0)
    st.session_state.setdefault("last_run_id", "")


def main() -> None:
    st.set_page_config(page_title="Demo app")
    _state()
    service = get_service()

    t1, t2, t3 = st.tabs(["База знань", "Створення рецепту (команда агентів)", "Історія і метрики"])

    with t1:
        for item in st.session_state["chat"]:
            st.write(item)
        q = st.chat_input("Питання")
        if q:
            res = service.ask(q)
            st.session_state["chat"].append(res.answer)
            st.write(res.answer)

    with t2:
        req = st.text_area("Опис")
        run_disabled = st.session_state["team_runs"] >= MAX_TEAM_RUNS
        if st.button("Запустити", disabled=run_disabled):
            with st.status("run", expanded=True) as status:
                result = service.run_team(req, on_event=lambda e: status.write(e["label"]))
                status.update(label="done", state="complete")
            st.session_state["team_runs"] += 1
            st.session_state["last_run_id"] = result.run_id
            st.markdown(result.report_md)
            st.dataframe(pd.DataFrame(result.report_json["draft"]["ingredients"]))
            st.download_button("recipes", data=json.dumps(result.report_json), file_name="recipes.json")

        reviewer = st.text_input("Рецензент")
        confirmed = st.checkbox("Підтверджую")
        if st.button("Зберегти", disabled=not (reviewer.strip() and confirmed)):
            saved = service.save_recipe(st.session_state["last_run_id"], reviewer, confirmed)
            st.write(saved["note_path"])

    with t3:
        h = service.history()
        st.metric("Запусків", h["metrics"]["total_runs"])


if __name__ == "__main__":
    main()
