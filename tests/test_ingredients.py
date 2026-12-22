"""Unit tests for ingredient payload building."""
import pytest

from monsieur_cuisine_mcp.recipes import ingredients


class TestBuildIngredient:
    def test_basic_shape(self):
        result = ingredients._build_ingredient(
            {"name": "flour", "amount": 200, "unit": "g"}, order=3
        )
        assert result == {
            "name": "flour", "amount": "200", "unit": "g", "order": 3,
        }

    def test_missing_name_raises(self):
        with pytest.raises(ValueError, match="needs a 'name'"):
            ingredients._build_ingredient({"amount": "1"}, order=0)

    def test_positive_system_id_included(self):
        result = ingredients._build_ingredient(
            {"name": "flour", "system_ingredient_id": 42}, order=0
        )
        assert result["systemIngredientId"] == 42

    @pytest.mark.parametrize("bad_id", [0, -1])
    def test_non_positive_system_id_raises(self, bad_id):
        with pytest.raises(ValueError, match="positive id"):
            ingredients._build_ingredient(
                {"name": "flour", "system_ingredient_id": bad_id}, order=0
            )

    def test_explicit_order_wins(self):
        result = ingredients._build_ingredient({"name": "x", "order": 9}, order=0)
        assert result["order"] == 9


class TestDefaultIngredientGroupName:
    @pytest.mark.parametrize(
        ("language", "expected"),
        [
            ("pl-PL", "Składniki ogólne"),
            ("en-US", "General Ingredients"),
            ("de-DE", "Allgemeine Zutaten"),
            ("xx-XX", "General Ingredients"),  # unknown locale fallback
        ],
    )
    def test_localized_names(self, language, expected):
        assert ingredients._default_ingredient_group_name(language) == expected


class TestBuildIngredientGroups:
    def test_flat_ingredients_become_default_group(self):
        groups = ingredients._build_ingredient_groups(
            [{"name": "flour", "amount": "200"}], None, "en-US"
        )
        assert len(groups) == 1
        assert groups[0]["name"] == "General Ingredients"
        assert groups[0]["isDefault"] is True
        assert groups[0]["order"] == 0
        assert groups[0]["ingredients"][0]["order"] == 0

    def test_named_groups_follow_the_default_one(self):
        groups = ingredients._build_ingredient_groups(
            [{"name": "flour"}],
            [{"name": "Sauce", "ingredients": [{"name": "tomato"}]}],
            "en-US",
        )
        assert len(groups) == 2
        assert groups[0]["isDefault"] is True
        assert groups[1]["name"] == "Sauce"
        assert groups[1]["isDefault"] is False
        assert groups[1]["order"] == 1

    def test_named_groups_only(self):
        groups = ingredients._build_ingredient_groups(
            None, [{"name": "Dough", "ingredients": [{"name": "flour"}]}], "en-US"
        )
        # First group is always the default one, even when named.
        assert groups[0]["name"] == "Dough"
        assert groups[0]["isDefault"] is True

    def test_nothing_supplied(self):
        assert ingredients._build_ingredient_groups(None, None) == []
