"""Unit tests for nutrient payload building and merging."""
from monsieur_cuisine_mcp.recipes import nutrients


class TestBuildNutrients:
    def test_rounds_to_whole_numbers(self):
        result = nutrients._build_nutrients(450.4, 40.2, None, 15.6)
        assert result == [
            {"name": "calories", "amount": 450, "unit": "kCal"},
            {"name": "protein", "amount": 40, "unit": "g"},
            {"name": "fat", "amount": 16, "unit": "g"},
        ]

    def test_none_values_are_omitted(self):
        assert nutrients._build_nutrients(None, None, None, None) == []

    def test_units_are_fixed(self):
        result = nutrients._build_nutrients(100, 5, 10, 2)
        units = {n["name"]: n["unit"] for n in result}
        assert units == {"calories": "kCal", "protein": "g", "carbohydrate": "g", "fat": "g"}


class TestMergeNutrients:
    def test_supplied_values_overwrite_only_their_own(self):
        existing = [
            {"name": "protein", "amount": 30, "unit": "g"},
            {"name": "fat", "amount": 5, "unit": "g"},
        ]
        merged = nutrients._merge_nutrients(existing, calories=400.6, protein=None,
                                            carbohydrate=None, fat=None)
        by_name = {n["name"]: n for n in merged}
        assert by_name["protein"]["amount"] == 30  # kept
        assert by_name["fat"]["amount"] == 5       # kept
        assert by_name["calories"]["amount"] == 401  # added, rounded

    def test_supplied_value_overwrites_existing(self):
        existing = [{"name": "calories", "amount": 400, "unit": "kCal"}]
        merged = nutrients._merge_nutrients(existing, 300, None, None, None)
        assert merged[0]["amount"] == 300

    def test_none_existing_starts_from_scratch(self):
        merged = nutrients._merge_nutrients(None, None, 20, None, None)
        assert merged == [{"name": "protein", "amount": 20, "unit": "g"}]

    def test_nothing_supplied_keeps_existing(self):
        existing = [{"name": "fat", "amount": 5, "unit": "g"}]
        assert nutrients._merge_nutrients(existing, None, None, None, None) == existing
