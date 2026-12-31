import httpx

from setup_check import check_groq_api_key


def test_groq_api_key_check_accepts_key_without_printing_it(monkeypatch):
    observed = {}

    def fake_get(url, headers, timeout):
        observed.update(url=url, headers=headers, timeout=timeout)
        return httpx.Response(200)

    monkeypatch.setattr("setup_check.httpx.get", fake_get)
    result = check_groq_api_key(
        "private-test-key",
        "https://api.groq.com/openai/v1/chat/completions",
    )

    assert result == (True, "API key accepted")
    assert observed["url"] == "https://api.groq.com/openai/v1/models"
    assert observed["headers"] == {"Authorization": "Bearer private-test-key"}
    assert observed["timeout"] == 5.0


def test_groq_api_key_check_reports_rejected_key(monkeypatch):
    monkeypatch.setattr(
        "setup_check.httpx.get",
        lambda *_args, **_kwargs: httpx.Response(401),
    )

    assert check_groq_api_key(
        "private-test-key",
        "https://api.groq.com/openai/v1/chat/completions",
    ) == (False, "API key rejected (HTTP 401)")


def test_groq_api_key_check_reports_connection_failure(monkeypatch):
    def fail_request(*_args, **_kwargs):
        raise httpx.ConnectError("unavailable")

    monkeypatch.setattr("setup_check.httpx.get", fail_request)

    assert check_groq_api_key(
        "private-test-key",
        "https://api.groq.com/openai/v1/chat/completions",
    ) == (False, "Could not reach Groq API (ConnectError)")
