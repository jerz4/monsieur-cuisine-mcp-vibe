"""Unit tests for the proxy-api client's error translation."""
import httpx
import pytest

from monsieur_cuisine_mcp.recipes import client


def _response(status_code: int, *, json_body=None, text_body=None):
    if json_body is not None:
        return httpx.Response(status_code, json=json_body)
    return httpx.Response(
        status_code, text=text_body or "", headers={"content-type": "text/html"}
    )


class TestLanguagePathPrefix:
    @pytest.mark.parametrize(
        ("language", "expected"),
        [("pl-PL", "pl"), ("en-US", "en"), ("EN", "en"), ("de-DE", "de")],
    )
    def test_prefix(self, language, expected):
        assert client._language_path_prefix(language) == expected


class TestApiErrorMessage:
    def test_message_with_code(self):
        response = _response(403, json_body={"code": 40008, "message": "Invalid category"})
        assert client._api_error_message(response) == "Invalid category (code 40008)"

    def test_zero_code_has_no_suffix(self):
        response = _response(400, json_body={"code": 0, "message": "Bad request"})
        assert client._api_error_message(response) == "Bad request"

    def test_json_without_message(self):
        response = _response(400, json_body={"code": 123})
        assert client._api_error_message(response) is None

    def test_non_json_body(self):
        response = _response(403, text_body="<html>blocked</html>")
        assert client._api_error_message(response) is None


class TestRaiseForMcStatus:
    def test_success_does_not_raise(self):
        assert client._raise_for_mc_status(_response(200, text_body="ok"), "GET x") is None

    def test_business_error_surfaces_api_message(self):
        response = _response(403, json_body={"code": 40008, "message": "Invalid category"})
        with pytest.raises(client.MCRequestError, match="Invalid category"):
            client._raise_for_mc_status(response, "POST create")

    def test_opaque_403_suggests_relogin(self):
        response = _response(403, text_body="blocked by Akamai")
        with pytest.raises(client.MCRequestError, match="monsieur-cuisine-mcp-login"):
            client._raise_for_mc_status(response, "POST create")

    def test_429_mentions_rate_limit(self):
        response = _response(429, text_body="slow down")
        with pytest.raises(client.MCRequestError, match="rate-limited"):
            client._raise_for_mc_status(response, "POST create")

    def test_5xx_warns_about_possible_duplicate(self):
        response = _response(502, text_body="bad gateway")
        with pytest.raises(client.MCRequestError, match="may have still succeeded"):
            client._raise_for_mc_status(response, "POST create")

    def test_other_errors_truncate_body(self):
        response = _response(400, text_body="x" * 500)
        with pytest.raises(client.MCRequestError) as exc_info:
            client._raise_for_mc_status(response, "PUT recipe")
        assert "failed (400)" in str(exc_info.value)
        assert len(str(exc_info.value)) < 400  # body is truncated
