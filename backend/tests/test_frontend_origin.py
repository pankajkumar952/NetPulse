import re
from pathlib import Path


FRONTEND = Path(__file__).resolve().parents[2] / "frontend" / "index.html"


def test_frontend_api_requests_use_serving_origin_only():
    html = FRONTEND.read_text(encoding="utf-8")
    script_match = re.search(r"<script>(.*)</script>", html, re.DOTALL)
    assert script_match is not None
    script = script_match.group(1)

    assert "netpulse_api_url" not in script
    assert 'searchParams.get("api")' not in script
    assert 'id="api-base"' not in html

    api_base = re.search(r"function apiBase\(\)\s*\{([^}]*)\}", script)
    assert api_base is not None
    assert re.search(r"return\s+window\.location\.origin\s*;", api_base.group(1))


def test_frontend_has_responsive_target_management_controls():
    html = FRONTEND.read_text(encoding="utf-8")
    assert 'name="viewport"' in html
    assert 'id="target-add-form"' in html
    assert 'id="target-name"' in html
    assert 'id="target-address"' in html
    assert 'pattern="(?=.*[A-Za-z0-9])(?:[A-Za-z0-9._]|-){1,60}"' in html
    assert "Names must be unique." in html
    assert "function suggestTargetName(address)" in html
    assert "data-remove-target" in html
    assert "function apiErrorMessage(data, status)" in html
    assert "grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3" in html
    assert 'fetch(`${apiBase()}/api/targets`' in html
    assert 'method: "DELETE"' in html


def test_chatbot_has_tab_scoped_history_and_clear_controls():
    html = FRONTEND.read_text(encoding="utf-8")
    assert 'id="chat-history-toggle"' in html
    assert 'id="chat-clear"' in html
    assert 'id="chat-history-view"' in html
    assert "let chatHistory = [];" in html
    assert "function renderChatHistory()" in html
    assert "function clearChatConversation()" in html
    assert 'sessionStorage.setItem("netpulse_chat_history"' not in html
