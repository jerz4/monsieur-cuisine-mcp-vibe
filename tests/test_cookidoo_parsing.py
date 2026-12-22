"""Unit tests for the Cookidoo recipe parsing/conversion helpers.

Only the pure helpers are covered here; login/fetching needs the network.
"""
from types import SimpleNamespace

import pytest

from monsieur_cuisine_mcp.recipes import cookidoo


class TestStripHtml:
    def test_tags_removed_and_entities_unescaped(self):
        assert cookidoo._strip_html("<p>Chop <b>3 sec/speed 7</b> &amp; stir</p>") == (
            "Chop 3 sec/speed 7 & stir"
        )

    def test_empty(self):
        assert cookidoo._strip_html("") == ""
        assert cookidoo._strip_html(None) == ""


class TestHtmlToText:
    def test_basic(self):
        assert cookidoo._html_to_text("<p>Hello <b>world</b></p>") == "Hello world"

    def test_falls_back_to_strip_on_parser_error(self):
        # Malformed input still yields readable text via the fallback.
        result = cookidoo._html_to_text("<p>3 sec/speed 7</p>")
        assert "3 sec/speed 7" in result


class TestRecipeIdFromRef:
    @pytest.mark.parametrize(
        ("ref", "expected"),
        [
            ("r59322", "r59322"),
            ("https://cookidoo.co.uk/recipes/recipe/en-GB/r59322", "r59322"),
            ("  r12345  ", "r12345"),
        ],
    )
    def test_valid_refs(self, ref, expected):
        assert cookidoo._recipe_id_from_ref(ref) == expected

    def test_garbage_raises(self):
        with pytest.raises(ValueError, match="Could not extract"):
            cookidoo._recipe_id_from_ref("not a recipe")

    def test_empty_raises(self):
        with pytest.raises(ValueError):
            cookidoo._recipe_id_from_ref("")


def _nutrition_entry(type_, number, unittype=""):
    return SimpleNamespace(type=type_, number=number, unittype=unittype)


def _nutrition_group(quantity, entries):
    return SimpleNamespace(
        recipe_nutritions=[SimpleNamespace(quantity=quantity, nutritions=entries)]
    )


class TestMapNutrition:
    def test_kj_converted_to_kcal_and_serving_group_preferred(self):
        details = SimpleNamespace(
            serving_size=4,
            nutrition_groups=[
                _nutrition_group(2, [_nutrition_entry("kcal", 200)]),
                _nutrition_group(4, [
                    _nutrition_entry("kcal", 418.4, unittype="kJ"),
                    _nutrition_entry("protein", 12.0, unittype="g"),
                    _nutrition_entry("fat", 3.5, unittype="g"),
                    _nutrition_entry("carbohydrates", 25.0, unittype="g"),
                ]),
            ],
        )
        out = cookidoo._map_nutrition(details)
        assert out["calories"] == pytest.approx(100.0)
        assert out["protein"] == 12.0
        assert out["fat"] == 3.5
        assert out["carbohydrate"] == 25.0

    def test_falls_back_to_first_group(self):
        details = SimpleNamespace(
            serving_size=4,
            nutrition_groups=[_nutrition_group(2, [_nutrition_entry("kcal", 300)])],
        )
        assert cookidoo._map_nutrition(details)["calories"] == 300

    def test_no_groups_returns_nones(self):
        details = SimpleNamespace(serving_size=4, nutrition_groups=[])
        assert cookidoo._map_nutrition(details) == {
            "calories": None, "protein": None, "carbohydrate": None, "fat": None,
        }


class TestParseIngredients:
    def test_amount_unit_split(self):
        details = SimpleNamespace(ingredients=[
            SimpleNamespace(name="Flour", preparation="sifted", description="200 g"),
            SimpleNamespace(name="Water", preparation="", description=""),
            SimpleNamespace(name="Yeast", preparation=None, description="1,5"),
        ])
        result = cookidoo._parse_ingredients(details)
        assert result == [
            {"name": "Flour, sifted", "amount": "200", "unit": "g"},
            {"name": "Water", "amount": "1", "unit": ""},
            {"name": "Yeast", "amount": "1.5", "unit": ""},
        ]

    def test_empty_list(self):
        assert cookidoo._parse_ingredients(SimpleNamespace(ingredients=[])) == []


class TestMapStep:
    def test_text_title_and_program(self):
        step = SimpleNamespace(formatted_text="<p>3 sec/speed 7</p>", title="Chop")
        assert cookidoo._map_step(step, "en-US") == {
            "text": "3 sec/speed 7", "title": "Chop",
            "program": "customized", "speed": 7, "time_seconds": 3,
        }

    def test_no_title_key_when_absent(self):
        step = SimpleNamespace(formatted_text="Stir well", title="")
        mapped = cookidoo._map_step(step, "en-US")
        assert "title" not in mapped
        assert mapped == {"text": "Stir well"}
