"""Unit tests for Paprika -> MC category/complexity/serving mapping and
export selection."""
import pytest

from monsieur_cuisine_mcp.recipes import paprika

MC_CATEGORIES = [
    {"id": 1, "name": "Soups"},
    {"id": 2, "name": "Desserts"},
    {"id": 3, "name": "Salads"},
    {"id": 4, "name": "Main dishes"},
    {"id": 5, "name": "Bread"},
]

MC_LEVELS = [
    {"id": 10, "name": "Easy"},
    {"id": 11, "name": "Medium"},
    {"id": 12, "name": "Hard"},
]


class TestMapCategories:
    def test_keyword_rule_picks_matching_category(self):
        ids = paprika._map_categories(["Soup"], "Pumpkin soup", MC_CATEGORIES)
        assert ids == [1]

    def test_direct_name_match(self):
        # An MC category name that is a substring of the Paprika labels wins.
        ids = paprika._map_categories(["Salad"], "Any title", MC_CATEGORIES)
        assert 3 in ids

    def test_title_used_when_no_categories(self):
        ids = paprika._map_categories([], "Classic beef curry", MC_CATEGORIES)
        assert 4 in ids  # main|dish|course keyword rule

    def test_fallback_to_main_when_nothing_matches(self):
        ids = paprika._map_categories([], "Mystery", MC_CATEGORIES)
        assert ids == [4]

    def test_max_three_categories(self):
        ids = paprika._map_categories(
            ["Soup", "Dessert", "Salad", "Bread"], "soup salad dessert bread", MC_CATEGORIES
        )
        assert len(ids) <= 3

    def test_empty_mc_categories(self):
        assert paprika._map_categories(["Soup"], "soup", []) == []


class TestMapComplexity:
    def test_exact_match(self):
        assert paprika._map_complexity("Medium", MC_LEVELS) == 11

    def test_case_insensitive(self):
        assert paprika._map_complexity("easy", MC_LEVELS) == 10

    def test_unknown_difficulty_falls_back_to_easy(self):
        assert paprika._map_complexity("Impossible", MC_LEVELS) == 10

    def test_empty_difficulty_falls_back_to_easy(self):
        assert paprika._map_complexity("", MC_LEVELS) == 10

    def test_no_levels_returns_none(self):
        assert paprika._map_complexity("Easy", []) is None


class TestPickServingUnit:
    def test_portion_style_preferred(self):
        assert paprika._pick_serving_unit(["cups", "portions"]) == "portions"

    def test_non_english_portion_unit_is_first(self):
        # "porcje" does not contain "portion", so the first unit is used.
        assert paprika._pick_serving_unit(["porcje", "sztuki"]) == "porcje"

    def test_empty_list_falls_back(self):
        assert paprika._pick_serving_unit([]) == "portions"


class TestSelectRecipes:
    RECIPES = [
        {"name": "Tomato soup"},
        {"name": "Chicken curry"},
        {"name": "Tomato bruschetta"},
    ]

    def test_none_selects_everything(self):
        assert len(paprika._select_recipes(self.RECIPES, None)) == 3

    def test_substring_filter_case_insensitive(self):
        selected = paprika._select_recipes(self.RECIPES, ["tomato"])
        assert [r["name"] for r in selected] == ["Tomato soup", "Tomato bruschetta"]

    def test_multiple_filters_deduplicated(self):
        selected = paprika._select_recipes(self.RECIPES, ["tomato", "soup"])
        assert [r["name"] for r in selected] == ["Tomato soup", "Tomato bruschetta"]

    def test_unknown_name_raises_with_available_list(self):
        with pytest.raises(ValueError, match="No recipe matching 'pizza'"):
            paprika._select_recipes(self.RECIPES, ["pizza"])
