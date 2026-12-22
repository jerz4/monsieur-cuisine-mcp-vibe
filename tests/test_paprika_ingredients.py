"""Unit tests for the Paprika ingredient / quantity / nutrition parsers."""
import pytest

from monsieur_cuisine_mcp.recipes import paprika


# ---------------------------------------------------------------------------
# _expand_fractions
# ---------------------------------------------------------------------------


class TestExpandFractions:
    def test_mixed_number_with_half(self):
        # Regression: "1½" used to become "10.5" (digit + "0.5" concatenated
        # without a decimal point).
        assert paprika._expand_fractions("1½ cups") == "1.5 cups"

    def test_mixed_number_with_quarter(self):
        assert paprika._expand_fractions("2¼ tsp") == "2.25 tsp"

    def test_standalone_fraction_gets_leading_space(self):
        assert paprika._expand_fractions("½ cup") == " 0.5 cup"

    def test_text_without_fractions_unchanged(self):
        assert paprika._expand_fractions("200 g flour") == "200 g flour"

    def test_multiple_fractions(self):
        result = paprika._expand_fractions("1½ + ¾")
        assert "1.5" in result and "0.75" in result


# ---------------------------------------------------------------------------
# _normalize_amount
# ---------------------------------------------------------------------------


class TestNormalizeAmount:
    def test_range_dashes_to_hyphen(self):
        assert paprika._normalize_amount("1 - 2") == "1-2"
        assert paprika._normalize_amount("1 – 2") == "1-2"

    def test_comma_decimal_to_dot(self):
        assert paprika._normalize_amount("1,5") == "1.5"

    def test_whitespace_collapsed(self):
        assert paprika._normalize_amount("  30   g ") == "30 g"

    def test_fraction_kept_readable(self):
        assert paprika._normalize_amount("1 1/2") == "1 1/2"


# ---------------------------------------------------------------------------
# _parse_ingredient_line
# ---------------------------------------------------------------------------


class TestParseIngredientLine:
    def test_amount_unit_name(self):
        assert paprika._parse_ingredient_line("30 g olive oil") == {
            "amount": "30", "unit": "g", "name": "olive oil",
        }

    def test_plural_unit(self):
        assert paprika._parse_ingredient_line("2 cups flour") == {
            "amount": "2", "unit": "cups", "name": "flour",
        }

    def test_mixed_number_quantity(self):
        parsed = paprika._parse_ingredient_line("1 1/2 cups milk")
        assert parsed == {"amount": "1 1/2", "unit": "cups", "name": "milk"}

    def test_unicode_fraction_quantity(self):
        parsed = paprika._parse_ingredient_line("1½ cups flour")
        assert parsed == {"amount": "1.5", "unit": "cups", "name": "flour"}

    def test_range_quantity(self):
        parsed = paprika._parse_ingredient_line("1 - 2 garlic cloves")
        assert parsed == {"amount": "1-2", "unit": "", "name": "garlic cloves"}

    def test_comma_decimal_quantity(self):
        parsed = paprika._parse_ingredient_line("1,5 l water")
        assert parsed == {"amount": "1.5", "unit": "l", "name": "water"}

    def test_adjective_first_word_is_not_stolen_as_unit(self):
        # "brown" is not a known unit, so it stays part of the name.
        parsed = paprika._parse_ingredient_line("1 brown onion")
        assert parsed == {"amount": "1", "unit": "", "name": "brown onion"}

    def test_juice_of_quantity(self):
        parsed = paprika._parse_ingredient_line("juice of 2 lemons")
        assert parsed == {"amount": "2", "unit": "", "name": "juice of 2 lemons"}

    def test_buried_number_kept_as_amount(self):
        parsed = paprika._parse_ingredient_line("simmer with 2 tbsp butter")
        assert parsed["amount"] == "2"
        assert parsed["name"] == "simmer with 2 tbsp butter"

    def test_bullet_prefix_stripped(self):
        parsed = paprika._parse_ingredient_line("- 200 g flour")
        assert parsed == {"amount": "200", "unit": "g", "name": "flour"}

    def test_taste_lines_get_to_taste(self):
        assert paprika._parse_ingredient_line("Salt and pepper")["amount"] == "to taste"
        assert paprika._parse_ingredient_line("Paprika, to taste")["amount"] == "to taste"

    def test_bare_line_falls_back_to_one(self):
        assert paprika._parse_ingredient_line("a pinch of something odd")["amount"] == "1"

    def test_empty_line_returns_none(self):
        assert paprika._parse_ingredient_line("   ") is None

    def test_trailing_comma_after_unit(self):
        parsed = paprika._parse_ingredient_line("300 g, flour")
        assert parsed == {"amount": "300", "unit": "g", "name": "flour"}


class TestParseIngredients:
    def test_multiline_block(self):
        raw = "200 g flour\n1 tsp salt\n\n500 ml water"
        parsed = paprika._parse_ingredients(raw)
        assert len(parsed) == 3
        assert parsed[0] == {"amount": "200", "unit": "g", "name": "flour"}
        assert parsed[2] == {"amount": "500", "unit": "ml", "name": "water"}

    def test_empty_input(self):
        assert paprika._parse_ingredients("") == []
        assert paprika._parse_ingredients(None) == []


# ---------------------------------------------------------------------------
# _parse_servings
# ---------------------------------------------------------------------------


class TestParseServings:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("12 portions", 12),
            ("2 or 4 servings", 2),  # first plausible integer wins
            ("Serves 6", 6),
            ("", 4),   # garbage falls back to 4
            (None, 4),
            ("0 servings", 4),  # zero is not plausible
        ],
    )
    def test_servings(self, raw, expected):
        assert paprika._parse_servings(raw) == expected


# ---------------------------------------------------------------------------
# _parse_minutes
# ---------------------------------------------------------------------------


class TestParseMinutes:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            ("1 h", 60),
            ("1 hour 45 minutes", 105),
            ("15 hrs 50 mins", 950),
            ("10 mins", 10),
            ("30 sec", 1),  # sub-minute rounds up to the API minimum of 1
            ("10", 10),     # bare number is read as minutes
            ("", None),
            (None, None),
            ("some time", None),
        ],
    )
    def test_minutes(self, raw, expected):
        assert paprika._parse_minutes(raw) == expected


# ---------------------------------------------------------------------------
# _parse_nutrition
# ---------------------------------------------------------------------------


class TestParseNutrition:
    def test_kcal_direct(self):
        assert paprika._parse_nutrition("320 kcal per serving") == {"calories": 320.0}

    def test_kj_converted_to_kcal(self):
        raw = "Calories: 418.4 kJ\nProtein: 12 g\nFat: 3.4 g\nCarbohydrates: 20 g"
        out = paprika._parse_nutrition(raw)
        assert out["calories"] == pytest.approx(100.0)
        assert out["protein"] == 12.0
        assert out["fat"] == 3.4
        assert out["carbohydrate"] == 20.0

    def test_kj_line_with_kcal_mentioned_elsewhere_is_not_converted(self):
        raw = "Calories: 418.4 kcal\nProtein: 12 g"
        out = paprika._parse_nutrition(raw)
        assert out["calories"] == 418.4

    def test_empty_block(self):
        assert paprika._parse_nutrition("") == {}
        assert paprika._parse_nutrition(None) == {}

    def test_partial_block_only_reads_what_is_present(self):
        out = paprika._parse_nutrition("Protein 15g")
        assert out == {"protein": 15.0}
