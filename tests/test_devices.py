"""Unit tests for the device-program catalog and step/mode payload building."""
import pytest

from monsieur_cuisine_mcp.recipes import devices


class TestNormalizeProgram:
    def test_snake_case_passes_through(self):
        assert devices._normalize_program("sous_vide") == "sous_vide"

    def test_camel_case_converted(self):
        assert devices._normalize_program("sousVide") == "sous_vide"
        assert devices._normalize_program("foodProcessor") == "food_processor"

    def test_unknown_program_raises(self):
        with pytest.raises(ValueError, match="Unknown device program"):
            devices._normalize_program("turbo_charger")


class TestEggTexture:
    def test_snake_case_passes_through(self):
        assert devices._egg_texture("waxy_soft") == "waxy_soft"

    def test_camel_case_converted(self):
        assert devices._egg_texture("waxySoft") == "waxy_soft"

    def test_invalid_raises(self):
        with pytest.raises(ValueError, match="Invalid egg_texture"):
            devices._egg_texture("crunchy")


class TestBuildStepMode:
    def test_no_program_returns_none(self):
        assert devices._build_step_mode({"text": "Stir"}) is None

    def test_customized_full(self):
        mode = devices._build_step_mode({
            "program": "customized", "speed": 7, "time_seconds": 120,
            "temperature_celsius": 90, "reverse": True,
        })
        assert mode == {
            "type": "customized",
            "modeSetting": None,
            "deviceSettings": [{
                "order": 0, "time": 120, "speed": 7,
                "temperature": 90, "clockwise": False,
            }],
        }

    def test_customized_default_rotation_is_clockwise(self):
        mode = devices._build_step_mode({"program": "customized", "speed": 1})
        assert mode["deviceSettings"][0]["clockwise"] is True

    def test_cooking_eggs_derives_time_from_size_and_texture(self):
        mode = devices._build_step_mode({
            "program": "cooking_eggs", "egg_size": "large", "egg_texture": "hard",
        })
        assert mode["modeSetting"] == {"size": "large", "texture": "hard"}
        assert mode["deviceSettings"][0]["time"] == 18 * 60

    def test_cooking_eggs_defaults(self):
        mode = devices._build_step_mode({"program": "cooking_eggs"})
        assert mode["modeSetting"] == {"size": "medium", "texture": "soft"}
        assert mode["deviceSettings"][0]["time"] == 10 * 60

    def test_precleaning_defaults(self):
        mode = devices._build_step_mode({"program": "precleaning"})
        assert mode["modeSetting"] == {"duration": "short"}
        assert mode["deviceSettings"][0]["time"] == devices.PRECLEANING_DEFAULT_SECONDS

    def test_precleaning_invalid_duration_raises(self):
        with pytest.raises(ValueError, match="Invalid cleaning_duration"):
            devices._build_step_mode({"program": "precleaning", "cleaning_duration": "deep"})

    def test_program_without_settings_raises(self):
        with pytest.raises(ValueError, match="needs at least one setting"):
            devices._build_step_mode({"program": "kneading"})

    def test_scale_weight(self):
        mode = devices._build_step_mode({"program": "scale", "weight_grams": 250})
        assert mode["deviceSettings"][0] == {"order": 0, "weight": 250}


class TestDefaultStepTitle:
    @pytest.mark.parametrize(
        ("language", "index", "expected"),
        [
            ("pl-PL", 1, "Krok 1"),
            ("en-US", 3, "Step 3"),
            ("de-DE", 2, "Schritt 2"),
            ("fr-FR", 1, "Étape 1"),
            ("xx-XX", 1, "Step 1"),  # unknown locale falls back to English
        ],
    )
    def test_titles(self, language, index, expected):
        assert devices._default_step_title(language, index) == expected


class TestBuildApiSteps:
    def test_string_steps_get_localized_default_titles(self):
        steps = devices._build_api_steps(["Mix", "Chop"], "pl-PL")
        assert steps == [
            {"title": "Krok 1", "description": "Mix"},
            {"title": "Krok 2", "description": "Chop"},
        ]

    def test_explicit_title_is_kept(self):
        steps = devices._build_api_steps(
            [{"title": "My title", "text": "Do the thing"}], "en-US"
        )
        assert steps == [{"title": "My title", "description": "Do the thing"}]

    def test_program_step_carries_mode(self):
        steps = devices._build_api_steps(
            [{"text": "Weigh", "program": "scale", "weight_grams": 100}], "en-US"
        )
        assert steps[0]["mode"]["type"] == "scale"
        assert steps[0]["mode"]["deviceSettings"][0]["weight"] == 100

    def test_empty_steps(self):
        assert devices._build_api_steps(None, "en-US") == []
        assert devices._build_api_steps([], "en-US") == []
