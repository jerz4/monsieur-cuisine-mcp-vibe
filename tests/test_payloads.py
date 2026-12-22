"""Unit tests for the GET -> PUT recipe payload reverse-mapping."""
from monsieur_cuisine_mcp.recipes import payloads


class TestServingToPutPayload:
    def test_read_only_fields_dropped(self):
        serving = {
            "id": 99, "icon": "x", "isDefault": True, "amount": 4, "unit": "portions",
            "instruction": "", "preparationTime": 15, "readyInTime": 45,
            "steps": [{"id": 1, "title": "A", "description": "Do A", "icon": "i"}],
            "ingredientGroups": [],
        }
        result = payloads._serving_to_put_payload(serving)
        assert result == {
            "isDefault": True, "amount": 4, "unit": "portions", "instruction": "",
            "preparationTime": 15, "readyInTime": 45,
            "steps": [{"title": "A", "description": "Do A"}],
            "ingredientGroups": [],
        }

    def test_mode_preserved_verbatim(self):
        mode = {"type": "scale", "modeSetting": None,
                "deviceSettings": [{"order": 0, "weight": 200}]}
        serving = {"steps": [{"title": "Weigh", "description": "Weigh it", "mode": mode}]}
        result = payloads._serving_to_put_payload(serving)
        assert result["steps"][0]["mode"] == mode

    def test_ingredient_shape_and_optional_flags(self):
        serving = {
            "ingredientGroups": [{
                "name": "General", "isDefault": True, "order": 0,
                "ingredients": [
                    {"name": "flour", "amount": 200, "unit": "g", "order": 0},
                    {"name": "yeast", "amount": "1", "unit": "tsp", "order": 1,
                     "systemIngredientId": 0},  # non-positive id dropped
                    {"name": "salt", "amount": "to taste", "unit": "", "order": 2,
                     "systemIngredientId": 42, "isOptional": True},
                ],
            }],
        }
        result = payloads._serving_to_put_payload(serving)
        ing = result["ingredientGroups"][0]["ingredients"]
        assert ing[0]["amount"] == "200"  # amount stringified
        assert "systemIngredientId" not in ing[1]
        assert ing[2]["systemIngredientId"] == 42
        assert ing[2]["isOptional"] is True

    def test_defaults_for_missing_fields(self):
        result = payloads._serving_to_put_payload({})
        assert result["preparationTime"] == 1
        assert result["readyInTime"] == 1
        assert result["steps"] == []


class TestRecipeToPutPayload:
    def test_nested_ids_flattened(self):
        recipe = {
            "id": 7, "status": "draft", "source": "member",
            "languageLocale": "en-US", "title": "Test",
            "deviceTypes": [{"id": 13}, {"id": None}],
            "allowSocialSharing": False,
            "complexity": {"id": 3, "name": "Easy"},
            "categories": [{"id": 5}, {"id": 6}],
            "nutrients": [{"name": "calories", "amount": 400, "unit": "kCal"}],
            "thumbnail": {"landscapeMedia": {"id": 11}, "portraitMedia": {"id": 12}},
            "servingSizes": [{"amount": 2}],
        }
        result = payloads._recipe_to_put_payload(recipe)
        assert result["deviceTypeIds"] == [13]
        assert result["complexityId"] == 3
        assert result["categoryIds"] == [5, 6]
        assert result["thumbnail"] == {"portraitMediaId": 12, "landscapeMediaId": 11}
        assert result["servingSizes"][0]["amount"] == 2

    def test_description_only_when_present(self):
        assert "description" not in payloads._recipe_to_put_payload({"title": "x"})
        assert payloads._recipe_to_put_payload({"description": "d"})["description"] == "d"

    def test_media_without_ids_skipped(self):
        result = payloads._recipe_to_put_payload({"thumbnail": {"landscapeMedia": {}}})
        assert "thumbnail" not in result

    def test_empty_recipe_defaults(self):
        result = payloads._recipe_to_put_payload({})
        assert result["status"] == "draft"
        assert result["source"] == "member"
        assert result["title"] == ""


class TestEmptyServing:
    def test_shape(self):
        assert payloads._empty_serving() == {
            "isDefault": True, "amount": 0, "unit": "", "instruction": "",
            "preparationTime": 1, "readyInTime": 1, "steps": [], "ingredientGroups": [],
        }
