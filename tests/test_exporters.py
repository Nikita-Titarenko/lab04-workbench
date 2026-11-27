from pathlib import Path

from workbench.exporters import (
    export_ingredients_csv_bytes,
    export_recipe_json_bytes,
    save_to_vault,
)


def _sample_report():
    return {
        "status": "approved",
        "iterations": 1,
        "draft": {
            "title": "Салат",
            "ingredients": [
                {"id": 1, "name": "огірок", "quantity": 2, "unit": "шт", "type": "main", "parent_id": None},
                {"id": None, "name": "олія", "quantity": 20, "unit": "мл", "type": "liquid", "parent_id": None},
            ],
        },
        "translations": {
            "recipes": [
                {
                    "language": "en",
                    "ingredients": [
                        {"name": "cucumber", "quantity": 2, "unit": "pcs"},
                        {"name": "oil", "quantity": 20, "unit": "ml"},
                    ],
                }
            ]
        },
    }


def test_export_recipe_json_contains_keys():
    payload = export_recipe_json_bytes(_sample_report()).decode("utf-8")
    assert '"recipe"' in payload
    assert '"translations"' in payload


def test_export_ingredients_csv_has_status_and_parent():
    csv_text = export_ingredients_csv_bytes(_sample_report()).decode("utf-8")
    assert "parentId" in csv_text
    assert "found_in_db" in csv_text
    assert "created_new" in csv_text


def test_save_to_vault_does_not_overwrite(tmp_path: Path):
    first = save_to_vault(tmp_path, "Тест", "body")
    second = save_to_vault(tmp_path, "Тест", "body")
    assert first.exists()
    assert second.exists()
    assert first != second
