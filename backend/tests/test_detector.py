import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.analyzer import analyze_incident, analyze_incident_with_source
from app.db import fetch_recent_incidents, persist_incident
from app.detector import detect_latency_anomaly
from app.recovery import RecoveryEngine


def test_warmup_and_spike():
    assert detect_latency_anomaly([12, 14], 80)["reason"] == "warming_up"
    spike = detect_latency_anomaly([20, 21, 19, 20, 22, 20], 190)
    assert spike["is_anomaly"] is True
    assert spike["z_score"] > 2.5


def test_flat_baseline_no_false_positive():
    # Identical samples used to trigger extreme z-scores on tiny jitter
    res = detect_latency_anomaly([20, 20, 20, 20, 20], 20.3)
    assert res["is_anomaly"] is False
    assert res["z_score"] < 1.0


def test_invalid_latency_rejected():
    with pytest.raises(ValueError):
        detect_latency_anomaly([20, 20, 20, 20, 20], -5.0)
    with pytest.raises(ValueError):
        detect_latency_anomaly([20, 20, 20, 20, 20], float("nan"))


def test_recovery_cooldown_and_reset():
    engine = RecoveryEngine(cooldown_seconds=60)
    first = asyncio.run(engine.trigger("router-1", None, dry_run=True))
    second = asyncio.run(engine.trigger("router-1", None, dry_run=True))
    assert first["status"] == "simulated"
    assert second["status"] == "skipped"
    assert "cooldown_active" in second["reason"]
    assert engine.cooldown_remaining("router-1") >= 1
    assert engine.reset_target("router-1") is True
    third = asyncio.run(engine.trigger("router-1", None, dry_run=True))
    assert third["status"] == "simulated"
    assert time.time() >= 0


def test_recovery_concurrent_cooldown():
    engine = RecoveryEngine(cooldown_seconds=60)

    async def run():
        return await asyncio.gather(
            engine.trigger("race-target", None, dry_run=True),
            engine.trigger("race-target", None, dry_run=True),
        )

    r1, r2 = asyncio.run(run())
    statuses = sorted([r1["status"], r2["status"]])
    assert statuses == ["simulated", "skipped"]


def test_recovery_webhook_status_handling():
    engine = RecoveryEngine(cooldown_seconds=0)
    mock_ok = MagicMock(status_code=200)
    mock_fail = MagicMock(status_code=500)

    with patch("app.recovery.httpx.AsyncClient.post", new=AsyncMock(return_value=mock_ok)):
        res_ok = asyncio.run(engine.trigger("gw-1", "http://example.local/hook", dry_run=False))
    assert res_ok["status"] == "executed"

    with patch("app.recovery.httpx.AsyncClient.post", new=AsyncMock(return_value=mock_fail)):
        res_fail = asyncio.run(engine.trigger("gw-1", "http://example.local/hook", dry_run=False))
    assert res_fail["status"] == "failed"
    assert res_fail["http_status"] == 500


def test_analyzer_fallback_and_groq_mock(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    msg_err = asyncio.run(analyze_incident("hyd-gw-02", 240.0, 0.35, 4.2))
    assert "Elevated failure rate" in msg_err
    msg_lat, src = asyncio.run(analyze_incident_with_source("auth-api", 180.0, 0.0, 3.8))
    assert "Latency anomaly" in msg_lat and src == "rule_based_fallback"

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    mock_resp = MagicMock(status_code=200)
    mock_resp.json.return_value = {"choices": [{"message": {"content": "Root cause: BGP flap."}}]}
    mock_post = AsyncMock(return_value=mock_resp)
    with patch("app.analyzer.httpx.AsyncClient.post", new=mock_post):
        ai_msg, ai_src = asyncio.run(analyze_incident_with_source("edge-1", 300.0, 0.1, 5.1))
    assert ai_msg == "Root cause: BGP flap." and ai_src == "groq"
    request_payload = mock_post.call_args.kwargs["json"]
    assert request_payload["model"] == "openai/gpt-oss-20b"
    assert request_payload["max_completion_tokens"] >= 512


def test_db_persist_status(monkeypatch):
    record = {
        "target": "gw-1",
        "latency_ms": 250.0,
        "error_rate": 0.3,
        "z_score": 4.5,
        "analysis": "test",
        "recovery": {"status": "simulated"},
    }
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_KEY", raising=False)
    assert asyncio.run(persist_incident(record))["persisted"] is False

    monkeypatch.setenv("SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "svc-key")
    mock_created = MagicMock(status_code=201)
    with patch("app.db.httpx.AsyncClient.post", new=AsyncMock(return_value=mock_created)):
        assert asyncio.run(persist_incident(record))["persisted"] is True


def test_db_fetch_status(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_KEY", raising=False)
    result = asyncio.run(fetch_recent_incidents())
    assert result["configured"] is False
    assert result["incidents"] == []


def test_chatbot_knowledge_base(monkeypatch):
    from app.chatbot import chat_with_assistant
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    stats = {"total_targets": 3, "healthy": 2, "degraded": 1, "total_incidents": 4, "cooldown_s": 60}

    r_who = asyncio.run(chat_with_assistant("Who created this website?", stats))
    assert "Er. Pankaj Kumar" in r_who["reply"]
    assert r_who["source"] == "knowledge_base_fallback"

    r_what = asyncio.run(chat_with_assistant("What is this website?", stats))
    assert "NetPulse AI" in r_what["reply"]

    r_how = asyncio.run(chat_with_assistant("How does it work?", stats))
    assert "Z-score" in r_how["reply"]

    r_ben = asyncio.run(chat_with_assistant("What are the benefits?", stats))
    assert "24/7" in r_ben["reply"]

    r_status = asyncio.run(chat_with_assistant("What is the live status?", stats))
    assert "3" in r_status["reply"] and "4" in r_status["reply"]

    r_hi = asyncio.run(chat_with_assistant("Hello", stats))
    assert "Hello" in r_hi["reply"]

    live_stats = {
        **stats,
        "warming_up": 1,
        "targets": [
            {
                "name": "core-router-01",
                "status": "healthy",
                "latency_ms": 24.5,
                "error_rate": 0,
                "z_score": 0.2,
                "cooldown_remaining_s": 12,
            }
        ],
    }
    r_live = asyncio.run(chat_with_assistant("Show monitored targets", live_stats))
    assert "core-router-01" in r_live["reply"]
    assert "24.5" in r_live["reply"]

    r_unknown = asyncio.run(chat_with_assistant("tell me", live_stats))
    assert "Please tell me" in r_unknown["reply"]

    r_math = asyncio.run(chat_with_assistant("What is 12 + 8?", stats))
    assert "20" in r_math["reply"]

    r_general = asyncio.run(chat_with_assistant("What is the capital of India?", stats))
    assert "New Delhi" in r_general["reply"]

    r_movie = asyncio.run(chat_with_assistant("any movies name", stats))
    assert "Inception" in r_movie["reply"]


def test_chatbot_groq_model_and_completion_limit(monkeypatch):
    from app.chatbot import chat_with_assistant

    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    response = MagicMock(status_code=200)
    response.json.return_value = {"choices": [{"message": {"content": "Live response"}}]}
    mock_post = AsyncMock(return_value=response)
    with patch("app.chatbot.httpx.AsyncClient.post", new=mock_post):
        result = asyncio.run(chat_with_assistant("Any general question?", {}))
    payload = mock_post.call_args.kwargs["json"]
    assert result["source"] == "groq"
    assert payload["model"] == "openai/gpt-oss-20b"
    assert payload["max_completion_tokens"] >= 1024
