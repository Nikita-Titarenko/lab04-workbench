import json
from pathlib import Path

from app import nodes


class FakeContext:
    def __init__(self):
        self.state = {"draft": {"ingredients": [{"name": "Томати", "quantity": 2, "unit": "шт", "type": "main"}]}}


def test_apply_ingredient_match_db_uses_real_json(tmp_path: Path, monkeypatch):
    db_file = tmp_path / "ingredients_db.json"
    db_file.write_text(json.dumps({"ingredients": [{"id": 1, "name": "томат", "parentId": None}]}, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(nodes, "INGREDIENT_DB_PATH", db_file)

    ctx = FakeContext()
    event = nodes.apply_ingredient_match_db(
        ctx,
        {
            "suggestions": [
                {"source_name": "Томати", "canonical_name": "томат", "parent_name": None},
            ]
        },
    )

    assert event.actions is not None
    assert event.actions.route == "ok"
    ingredient = ctx.state["draft"]["ingredients"][0]
    assert ingredient["id"] == 1
    assert ingredient["parent_id"] is None
