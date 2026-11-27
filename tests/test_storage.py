from pathlib import Path

from workbench.storage import RunStorage


def test_storage_add_get_and_metrics(tmp_path: Path):
    store = RunStorage(tmp_path / "workbench.db")
    run_id = store.add_run(
        kind="ask",
        input_text="q",
        output_text="a",
        llm_calls=2,
        tokens=10,
        seconds=0.5,
        details={"sources": ["A#B"]},
    )

    row = store.get_run(run_id)
    assert row is not None
    assert row.kind == "ask"
    assert row.details["sources"] == ["A#B"]

    metrics = store.metrics()
    assert metrics["total_runs"] == 1
    assert metrics["avg_llm_calls"] == 2.0


def test_storage_rating_and_saved_path(tmp_path: Path):
    store = RunStorage(tmp_path / "workbench.db")
    run_id = store.add_run(
        kind="team",
        input_text="req",
        output_text="out",
        llm_calls=4,
        tokens=50,
        seconds=1.1,
        details={},
    )
    store.set_rating(run_id, 1)
    store.set_saved_path(run_id, "Inbox/file.md")

    row = store.get_run(run_id)
    assert row is not None
    assert row.rating == 1
    assert row.saved_path == "Inbox/file.md"
