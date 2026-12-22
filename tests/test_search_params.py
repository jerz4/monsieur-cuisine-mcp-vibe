"""Unit tests for the public search query-parameter building."""
from monsieur_cuisine_mcp.recipes import search


def _pairs(**kwargs):
    defaults = dict(
        query=None, device_type=None, categories=None, ingredient_categories=None,
        complexity=None, duration_min=None, duration_max=None, rating_min=None,
        rating_max=None, media=None, source=None, calories_min=None,
        calories_max=None, protein_min=None, protein_max=None,
        carbohydrate_min=None, carbohydrate_max=None, fat_min=None, fat_max=None,
        sort_field="lastUpdated", sort_direction="DESC",
    )
    defaults.update(kwargs)
    params = search._build_search_params(**defaults)
    return params.multi_items()


class TestBuildSearchParams:
    def test_defaults_only_sort(self):
        assert _pairs() == [
            ("sortBy[0][field]", "lastUpdated"),
            ("sortBy[0][direction]", "DESC"),
        ]

    def test_query_and_categories(self):
        pairs = _pairs(query="soup", categories=["a", "b"])
        assert ("q", "soup") in pairs
        assert ("filters[category][]", "a") in pairs
        assert ("filters[category][]", "b") in pairs

    def test_nutrient_ranges(self):
        pairs = _pairs(calories_min=100, calories_max=400, fat_max=20.5)
        assert ("filters[nutrientsCalories][from]", "100") in pairs
        assert ("filters[nutrientsCalories][to]", "400") in pairs
        assert ("filters[nutrientsFat][to]", "20.5") in pairs

    def test_zero_is_kept(self):
        # `is not None` checks must not drop a legitimate 0.
        pairs = _pairs(duration_min=0, rating_min=0)
        assert ("filters[duration][from]", "0") in pairs
        assert ("filters[rating][from]", "0") in pairs

    def test_sort_overrides(self):
        pairs = _pairs(sort_field="rating", sort_direction="ASC")
        assert ("sortBy[0][field]", "rating") in pairs
        assert ("sortBy[0][direction]", "ASC") in pairs

    def test_device_media_source(self):
        pairs = _pairs(device_type="MC3.0", media="video", source="official")
        assert ("filters[deviceType]", "MC3.0") in pairs
        assert ("filters[media]", "video") in pairs
        assert ("filters[source]", "official") in pairs
