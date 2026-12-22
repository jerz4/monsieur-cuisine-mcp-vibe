"""Unit tests for the Thermomix-notation -> MC Smart device-program mapping."""
import pytest

from monsieur_cuisine_mcp.recipes import paprika


class TestDetectProgram:
    # -- scale / weighing --------------------------------------------------

    def test_weigh_grams(self):
        assert paprika._detect_program("Weigh 50 g of flour") == (
            "scale", {"weight_grams": 50},
        )

    def test_weigh_ounces_converted_to_grams(self):
        program, params = paprika._detect_program("weigh 2 oz butter")
        assert program == "scale"
        assert params["weight_grams"] == 57  # 2 * 28.3495 rounded

    def test_weighing_without_quantity_has_no_program(self):
        # A scale step needs a weight_grams, so a bare "on the scale" phrase
        # does not become a device program (it stays a plain text step).
        assert paprika._detect_program("place the chicken on the scale") == (None, {})

    # -- contiguous Thermomix directives ------------------------------------

    def test_time_speed_only(self):
        assert paprika._detect_program("Chop 3 sec/speed 7") == (
            "customized", {"speed": 7, "time_seconds": 3},
        )

    def test_time_temp_speed(self):
        assert paprika._detect_program("Sauté 5 min/120°C/speed 1") == (
            "customized", {"speed": 1, "time_seconds": 300, "temperature_celsius": 120},
        )

    def test_fahrenheit_converted(self):
        program, params = paprika._detect_program("212°F/reverse speed 1, 5 min")
        assert program == "customized"
        assert params["temperature_celsius"] == 100
        assert params["speed"] == 1
        assert params["reverse"] is True

    def test_only_first_directive_is_used(self):
        # Two directives in one sentence: numbers must not be mixed across them.
        program, params = paprika._detect_program(
            "chop 3 sec/speed 7, then sauté 3 min/120°C/speed 1"
        )
        assert program == "customized"
        assert params == {"speed": 7, "time_seconds": 3}

    # -- temperature + time without speed ------------------------------------

    def test_oven_bake_roast_is_roasting(self):
        assert paprika._detect_program("Bake at 180°C for 20 min") == (
            "roasting", {"temperature_celsius": 180, "time_seconds": 1200},
        )

    def test_at_or_below_100c_is_slow_cooking(self):
        assert paprika._detect_program("Simmer at 90°C for 30 min") == (
            "slow_cooking", {"temperature_celsius": 90, "time_seconds": 1800},
        )

    def test_hotter_without_speed_is_customized_speed_1(self):
        assert paprika._detect_program("Cook at 120°C for 15 min") == (
            "customized", {"temperature_celsius": 120, "time_seconds": 900, "speed": 1},
        )

    def test_varoma_maps_to_120c(self):
        program, params = paprika._detect_program("Steam on Varoma for 20 min")
        assert program == "steaming"
        assert params == {"time_seconds": 1200}

    # -- keyword-based fallbacks ---------------------------------------------

    def test_steam_with_time(self):
        assert paprika._detect_program("Steam the broccoli 10 min") == (
            "steaming", {"time_seconds": 600},
        )

    def test_knead_dough_with_time(self):
        assert paprika._detect_program("Knead the dough for 5 min") == (
            "kneading", {"time_seconds": 300},
        )

    def test_plain_text_has_no_program(self):
        assert paprika._detect_program("Season to taste and serve warm") == (None, {})

    def test_number_without_time_unit_is_not_a_program(self):
        assert paprika._detect_program("Combine 2 tbsp olive oil with basil") == (None, {})


class TestSplitStepTexts:
    def test_newlines_split(self):
        assert paprika._split_step_texts("Chop onion.\nAdd garlic.") == [
            "Chop onion.", "Add garlic.",
        ]

    def test_short_paragraph_not_split_on_sentences(self):
        # Under the 240-char threshold only ", then" boundaries split.
        assert paprika._split_step_texts("Chop. Then simmer. Done.") == [
            "Chop. Then simmer. Done.",
        ]

    def test_then_boundary_splits(self):
        # The comma stays attached to the first chunk (lookbehind split).
        assert paprika._split_step_texts("Chop the herbs, then add the oil") == [
            "Chop the herbs,", "add the oil",
        ]

    def test_heading_glued_to_next_step(self):
        result = paprika._split_step_texts("For the sauce:\nChop the tomato")
        assert result == ["For the sauce: Chop the tomato"]

    def test_long_paragraph_split_on_sentence_boundaries(self):
        para = (
            "Prepare the base mixture and keep it aside for later use while you continue. "
            "Meanwhile heat the oil in a large pan over medium heat until it is shimmering. "
            "Add the onions and cook them slowly until they are soft and nicely golden. "
            "Season everything with salt and pepper to taste and stir it all together well."
        )
        assert len(para) > 240
        assert len(paprika._split_step_texts(para)) == 4

    def test_empty_text(self):
        assert paprika._split_step_texts("") == []


class TestMapDirectionsToSteps:
    def test_program_and_plain_steps(self):
        steps = paprika._map_directions_to_steps("Chop 3 sec/speed 7\nAdd water")
        assert steps[0] == {
            "text": "Chop 3 sec/speed 7",
            "program": "customized", "speed": 7, "time_seconds": 3,
        }
        assert steps[1] == {"text": "Add water"}

    def test_no_title_is_set_so_create_recipe_fills_it(self):
        steps = paprika._map_directions_to_steps("Stir well")
        assert "title" not in steps[0]

    def test_empty_directions(self):
        assert paprika._map_directions_to_steps("") == []
