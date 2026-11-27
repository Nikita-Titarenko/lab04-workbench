from pathlib import Path

import pytest

from workbench.auth_storage import AuthStorage
from workbench.runner import RunResult
from workbench.service import WorkbenchService
from workbench.storage import RunStorage


class DummyTools:
    def search_knowledge(self, query: str, tag=None):
        return '<fragment source="[[Rules#Checks]]">test</fragment>'


def fake_runner(agent, text, on_event=None):
    name = getattr(agent, "name", "")
    if name == "kb":
        return RunResult(
            state={},
            trace=[],
            final_text="Відповідь [[Rules#Checks]]",
            tool_outputs=['<fragment source="[[Rules#Checks]]">x</fragment>'],
            llm_calls={"kb": 1},
            tokens=12,
            seconds=0.2,
        )
    if on_event:
        on_event({"t": 0.1, "label": "Чернетка рецепта", "text": "run"})
    return RunResult(
        state={
            "kb_context": "<fragment source=\"[[Rules#Checks]]\">x</fragment>",
            "report_json": {"draft": {"title": "R", "ingredients": []}, "translations": {"recipes": []}},
            "report_md": "# report",
        },
        trace=[{"node": "recipe_drafter"}],
        final_text="# report",
        tool_outputs=[],
        llm_calls={"team": 2},
        tokens=20,
        seconds=1.0,
    )


class A:
    def __init__(self, name):
        self.name = name


@pytest.fixture
def service(tmp_path: Path):
    return WorkbenchService(
        model="demo",
        storage=RunStorage(tmp_path / "workbench.db"),
        vault_path=tmp_path,
        kb_tools=DummyTools(),
        kb_search_fn=DummyTools().search_knowledge,
        kb_agent=A("kb"),
        team_agent=A("team"),
        runner_fn=fake_runner,
    )


def test_ask_returns_sources_and_logs(service: WorkbenchService):
    result = service.ask("правила")
    assert "Rules#Checks" in result.sources[0]
    history = service.history()
    assert history["metrics"]["total_runs"] == 1


def test_run_team_includes_kb_context(service: WorkbenchService):
    result = service.run_team("зроби рецепт")
    assert "Rules#Checks" in result.kb_context


def test_save_note_requires_title_and_text(service: WorkbenchService):
    with pytest.raises(ValueError):
        service.save_note(title="", fact_text="факт")
    with pytest.raises(ValueError):
        service.save_note(title="Заголовок", fact_text="")


def test_save_note_writes_and_marks_saved_when_related_run_provided(service: WorkbenchService):
    run = service.run_team("запит")
    saved = service.save_note(title="Test note", fact_text="Корисний факт", related_run_id=run.run_id)
    assert "note_path" in saved
    row = service.storage.get_run(run.run_id)
    assert row is not None
    assert row.saved_path is not None


def test_export_recipe_to_github_issue_success(service: WorkbenchService, monkeypatch: pytest.MonkeyPatch):
    AuthStorage(service.storage.db_path)
    recipe_payload = {
        "title": "Тестовий рецепт",
        "description": "Опис",
        "cooking_time_minutes": 25,
        "ingredients": [{"name": "сіль", "quantity": 1, "unit": "ч.л.", "type": "main"}],
        "steps": [
            "Підготуйте інгредієнти та робочу поверхню.",
            "Змішайте інгредієнти до однорідної консистенції.",
            "Подавайте страву одразу після приготування.",
        ],
    }
    recipe_id = service.storage.save_recipe(recipe=recipe_payload, report_json={}, review_status="saved")

    monkeypatch.setenv("GITHUB_TOKEN", "token")
    monkeypatch.setenv("GITHUB_REPO", "owner/repo")
    monkeypatch.setenv("GITHUB_API_BASE_URL", "https://api.github.com")
    monkeypatch.setenv("GITHUB_ISSUE_TITLE_PREFIX", "[Recipe]")
    monkeypatch.setenv("GITHUB_ISSUE_LABELS", "recipe,from-app")

    class _Resp:
        status_code = 201

        @staticmethod
        def json():
            return {
                "number": 42,
                "html_url": "https://github.com/owner/repo/issues/42",
                "url": "https://api.github.com/repos/owner/repo/issues/42",
            }

    def _fake_post(url, headers=None, json=None, timeout=0):
        assert url == "https://api.github.com/repos/owner/repo/issues"
        assert headers is not None
        assert headers.get("Authorization") == "Bearer token"
        assert json is not None
        assert "Тестовий рецепт" in str(json.get("title") or "")
        return _Resp()

    monkeypatch.setattr("workbench.service.requests.post", _fake_post)

    result = service.export_recipe_to_github_issue(recipe_id, exported_by="tester@example.com")
    assert result["recipe_id"] == recipe_id
    assert result["issue_number"] == 42
    assert result["issue_url"].endswith("/issues/42")


def test_export_recipe_to_github_issue_requires_github_config(service: WorkbenchService, monkeypatch: pytest.MonkeyPatch):
    AuthStorage(service.storage.db_path)
    recipe_payload = {
        "title": "Тестовий рецепт",
        "description": "Опис",
        "cooking_time_minutes": 25,
        "ingredients": [{"name": "сіль", "quantity": 1, "unit": "ч.л.", "type": "main"}],
        "steps": [
            "Підготуйте інгредієнти та робочу поверхню.",
            "Змішайте інгредієнти до однорідної консистенції.",
            "Подавайте страву одразу після приготування.",
        ],
    }
    recipe_id = service.storage.save_recipe(recipe=recipe_payload, report_json={}, review_status="saved")

    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.setenv("GITHUB_REPO", "owner/repo")

    with pytest.raises(ValueError):
        service.export_recipe_to_github_issue(recipe_id)
