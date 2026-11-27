import os
from pathlib import Path

from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parents[1]


def test_streamlit_renders_without_local_env_gate(monkeypatch):
    monkeypatch.setenv("WORKBENCH_SKIP_ENV_FILE", "1")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    monkeypatch.delenv("OBSIDIAN_VAULT", raising=False)
    monkeypatch.delenv("WORKBENCH_DB", raising=False)

    app = AppTest.from_file(str(ROOT / "streamlit_app.py"))
    app.run(timeout=10)

    assert not app.error


def test_demo_app_has_three_tabs():
    app = AppTest.from_file(str(ROOT / "tests" / "demo_app.py"))
    app.run()
    assert len(app.tabs) == 3


def test_demo_app_chat_flow():
    app = AppTest.from_file(str(ROOT / "tests" / "demo_app.py"))
    app.run()
    app.chat_input[0].set_value("Які правила?").run()
    assert any("Демо-відповідь" in str(item.value) for item in app.markdown)


def test_demo_app_run_and_save_buttons():
    app = AppTest.from_file(str(ROOT / "tests" / "demo_app.py"))
    app.run()

    run_button = next(button for button in app.button if button.label == "Запустити")
    run_button.click().run()

    save_button = next(button for button in app.button if button.label == "Зберегти")
    assert save_button.disabled is True

    app.text_input[0].set_value("Reviewer").run()
    app.checkbox[0].check().run()

    save_button = next(button for button in app.button if button.label == "Зберегти")
    assert save_button.disabled is False
