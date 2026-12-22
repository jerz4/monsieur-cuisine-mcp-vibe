"""Unit tests for the pre-publish recipe analysis."""
from monsieur_cuisine_mcp.recipes import analysis


def _recipe(**overrides):
    base = {
        "id": 1, "title": "Test recipe", "status": "draft",
        "servingSizes": [{
            "preparationTime": 10, "readyInTime": 40,
            "steps": [
                {"title": "Step 1", "description": "Chop everything finely",
                 "mode": {"type": "scale", "deviceSettings": []}},
                {"title": "Step 2", "description": "Cook until done"},
            ],
            "ingredientGroups": [{
                "name": "General Ingredients",
                "ingredients": [
                    {"name": "flour", "amount": "200", "unit": "g"},
                    {"name": "water", "amount": "500", "unit": "ml"},
                ],
            }],
        }],
        "nutrients": [{"name": "calories", "amount": 400, "unit": "kCal"}],
        "thumbnail": {"landscapeMedia": {"url": "https://example.com/img.jpg"}},
    }
    base.update(overrides)
    return base


class TestAnalyzeRecipeDetails:
    def test_complete_recipe_has_no_issues(self):
        result = analysis.analyze_recipe_details(_recipe())
        assert result["complete"] is True
        assert result["issues"] == []
        assert result["step_count"] == 2
        assert result["device_step_count"] == 1
        assert result["has_scale_step"] is True
        assert result["gram_ingredients"] == 1  # "g" counted, "ml" not

    def test_missing_quantity_is_an_issue(self):
        recipe = _recipe()
        recipe["servingSizes"][0]["ingredientGroups"][0]["ingredients"][0]["amount"] = ""
        result = analysis.analyze_recipe_details(recipe)
        assert result["complete"] is False
        assert any("missing quantity" in i for i in result["issues"])

    def test_gram_ingredients_without_scale_step_warn(self):
        recipe = _recipe()
        steps = recipe["servingSizes"][0]["steps"]
        steps[0].pop("mode")  # remove the scale step
        result = analysis.analyze_recipe_details(recipe)
        assert result["has_scale_step"] is False
        assert any("no scale step" in w for w in result["warnings"])

    def test_step_without_title_or_description_is_an_issue(self):
        recipe = _recipe()
        recipe["servingSizes"][0]["steps"].append({"title": "", "description": ""})
        result = analysis.analyze_recipe_details(recipe)
        assert any("missing title" in i for i in result["issues"])

    def test_title_falling_back_to_description_is_not_an_issue(self):
        recipe = _recipe()
        recipe["servingSizes"][0]["steps"][0]["title"] = ""  # description still present
        result = analysis.analyze_recipe_details(recipe)
        assert not any("missing title" in i for i in result["issues"])

    def test_missing_calories_warns(self):
        recipe = _recipe(nutrients=[{"name": "protein", "amount": 20, "unit": "g"}])
        result = analysis.analyze_recipe_details(recipe)
        assert any("calories" in w.lower() for w in result["warnings"])

    def test_missing_cover_photo_is_an_issue(self):
        recipe = _recipe(thumbnail={}, detailsImage={})
        result = analysis.analyze_recipe_details(recipe)
        assert any("Cover photo missing" in i for i in result["issues"])
        assert result["complete"] is False

    def test_details_image_counts_as_cover(self):
        recipe = _recipe(thumbnail={}, detailsImage={"landscapeMedia": {"url": "x"}})
        result = analysis.analyze_recipe_details(recipe)
        assert not any("Cover photo" in i for i in result["issues"])

    def test_empty_recipe(self):
        result = analysis.analyze_recipe_details({})
        assert result["complete"] is False
        assert result["issues"] == ["Cover photo missing."]
        assert any("calories" in w.lower() for w in result["warnings"])
