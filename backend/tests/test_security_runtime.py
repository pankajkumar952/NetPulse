import asyncio
import sqlite3
import socket
import time
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app import main
from app.recovery import RecoveryEngine


@pytest.fixture
def api_env(monkeypatch, tmp_path):
    monkeypatch.setattr(main, "AUTH_ENABLED", True)
    monkeypatch.setattr(main, "AUTH_USERNAME", "admin")
    monkeypatch.setattr(main, "AUTH_PASSWORD", "strong-test-password-2026")
    monkeypatch.setattr(main, "ALLOW_REGISTRATION", False)
    monkeypatch.setattr(main, "SESSION_TTL_SECONDS", 3600)
    monkeypatch.setattr(main, "LOGIN_RATE_LIMIT", 5)
    monkeypatch.setattr(main, "LOGIN_RATE_WINDOW_SECONDS", 60)
    monkeypatch.setattr(main, "MAX_TARGETS", 2)
    monkeypatch.setattr(main, "MAX_USER_ADDED_TARGETS", 2)
    monkeypatch.setattr(main, "INCIDENT_COOLDOWN_SECONDS", 60)
    monkeypatch.setattr(main, "AUTOPROBE_ENABLED", False)
    monkeypatch.setattr(main, "AUTOPROBE_TARGETS", ())
    monkeypatch.setattr(main, "autoprobe_task", None)
    monkeypatch.setattr(main, "added_targets", {})
    monkeypatch.setattr(main, "target_add_attempts", {})
    monkeypatch.setattr(main, "auth_sessions", {})
    monkeypatch.setattr(main, "login_attempts", {})
    monkeypatch.setattr(main, "history", {})
    monkeypatch.setattr(main, "target_state", {})
    monkeypatch.setattr(main, "last_incident_at", {})
    main.incidents.clear()
    monkeypatch.setattr(main, "recovery", RecoveryEngine(cooldown_seconds=60))

    monkeypatch.setattr(
        main,
        "fetch_recent_incidents",
        AsyncMock(return_value={"configured": False, "incidents": []}),
    )
    monkeypatch.setattr(
        main,
        "persist_incident",
        AsyncMock(return_value={"persisted": False, "reason": "not_configured"}),
    )
    monkeypatch.setattr(
        main,
        "analyze_incident_with_source",
        AsyncMock(return_value=("Test analysis", "rule_based_fallback")),
    )

    monkeypatch.setattr(main, "AUTH_DB", str(tmp_path / "users.sqlite"))
    test_db = main.init_auth_db()
    monkeypatch.setattr(main, "auth_db", test_db)
    yield main, TestClient(main.app)
    test_db.close()


def _login(client: TestClient) -> str:
    response = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "strong-test-password-2026"},
    )
    assert response.status_code == 200
    return response.json()["access_token"]


def test_public_registration_disabled_and_dashboard_reads_require_auth(api_env):
    _, client = api_env
    with client:
        health = client.get("/health")
        assert health.status_code == 200
        assert health.json() == {"status": "ok"}
        assert client.get("/api/config").json() == {
            "auth_enabled": True,
            "allow_registration": False,
        }
        assert client.post(
            "/api/auth/register",
            json={"username": "new-user", "password": "strong-password"},
        ).status_code == 403
        for path in ("/api/metrics", "/api/targets", "/api/incidents"):
            assert client.get(path).status_code == 401
        assert client.post(
            "/api/targets",
            json={"name": "site", "address": "https://example.com"},
        ).status_code == 401
        assert client.delete("/api/targets/site").status_code == 401


def test_login_rate_limit_and_expiring_session(api_env):
    app_module, client = api_env
    with client:
        for _ in range(5):
            assert client.post(
                "/api/auth/login",
                json={"username": "admin", "password": "bad-password"},
            ).status_code == 401
        assert client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "bad-password"},
        ).status_code == 429

    app_module.login_attempts.clear()
    with client:
        token = _login(client)
        app_module.auth_sessions[token] = ("admin", time.time() - 1)
        assert client.get(
            "/api/targets",
            headers={"Authorization": f"Bearer {token}"},
        ).status_code == 401
        assert token not in app_module.auth_sessions

        app_module.auth_sessions["expired-token"] = ("admin", time.time() - 1)
        _login(client)
        assert "expired-token" not in app_module.auth_sessions


def test_login_rate_limit_uses_valid_cloudflare_client_ip_not_x_forwarded_for(api_env, monkeypatch):
    app_module, client = api_env
    monkeypatch.setenv("RENDER", "true")
    app_module.LOGIN_RATE_LIMIT = 1
    with client:
        first = client.post(
            "/api/auth/login",
            headers={
                "CF-Connecting-IP": "198.51.100.24",
                "X-Forwarded-For": "192.0.2.10",
            },
            json={"username": "admin", "password": "bad-password"},
        )
        second = client.post(
            "/api/auth/login",
            headers=[
                ("CF-Connecting-IP", "198.51.100.24"),
                ("X-Forwarded-For", "192.0.2.99"),
            ],
            json={"username": "admin", "password": "bad-password"},
        )
        assert first.status_code == 401
        assert second.status_code == 429
        assert set(app_module.login_attempts) == {"198.51.100.24"}


@pytest.mark.parametrize("cloudflare_ip", [None, "198.51.100.999"])
def test_login_rate_limit_falls_back_to_socket_ip_for_missing_or_invalid_cloudflare_header(
    api_env, monkeypatch, cloudflare_ip
):
    app_module, client = api_env
    monkeypatch.setenv("RENDER", "true")
    with client:
        headers = {"X-Forwarded-For": "192.0.2.99"}
        if cloudflare_ip is not None:
            headers["CF-Connecting-IP"] = cloudflare_ip
        client.post(
            "/api/auth/login",
            headers=headers,
            json={"username": "admin", "password": "bad-password"},
        )
        assert set(app_module.login_attempts) == {"testclient"}


def test_login_rate_limit_ignores_forwarded_ips_outside_render(api_env, monkeypatch):
    app_module, client = api_env
    monkeypatch.delenv("RENDER", raising=False)
    with client:
        client.post(
            "/api/auth/login",
            headers={
                "CF-Connecting-IP": "198.51.100.24",
                "X-Forwarded-For": "198.51.100.33",
            },
            json={"username": "admin", "password": "bad-password"},
        )
        assert set(app_module.login_attempts) == {"testclient"}


def test_admin_password_is_updated_from_environment_on_startup(api_env):
    app_module, client = api_env
    with client:
        assert _login(client)

    app_module.AUTH_PASSWORD = "another-strong-test-password"
    with TestClient(app_module.app) as restarted_client:
        assert restarted_client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "strong-test-password-2026"},
        ).status_code == 401
        assert restarted_client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "another-strong-test-password"},
        ).status_code == 200


def test_default_password_rejected_at_startup(api_env):
    app_module, client = api_env
    app_module.AUTH_PASSWORD = "netpulse"
    with pytest.raises(RuntimeError, match="strong"):
        client.__enter__()


def test_missing_admin_password_is_rejected(api_env):
    app_module, _ = api_env
    app_module.AUTH_PASSWORD = ""
    with pytest.raises(RuntimeError, match="AUTH_PASSWORD"):
        app_module.validate_auth_configuration()


def test_cors_allows_only_configured_origin(api_env, monkeypatch):
    app_module, client = api_env
    cors = next(
        middleware for middleware in app_module.app.user_middleware
        if middleware.cls.__name__ == "CORSMiddleware"
    )
    monkeypatch.setitem(cors.kwargs, "allow_origins", ["https://dashboard.example"])
    monkeypatch.setattr(app_module.app, "middleware_stack", None)
    with client:
        allowed = client.options(
            "/api/metrics",
            headers={
                "Origin": "https://dashboard.example",
                "Access-Control-Request-Method": "GET",
            },
        )
        blocked = client.options(
            "/api/metrics",
            headers={
                "Origin": "https://attacker.example",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert allowed.headers["access-control-allow-origin"] == "https://dashboard.example"
        assert "access-control-allow-origin" not in blocked.headers


def test_ingest_rejects_webhook_and_caps_distinct_targets(api_env):
    app_module, client = api_env
    app_module.MAX_TARGETS = 1
    with client:
        token = _login(client)
        headers = {"Authorization": f"Bearer {token}"}
        rejected = client.post(
            "/api/ingest",
            headers=headers,
            json={"target": "one", "latency_ms": 10, "webhook_url": "http://127.0.0.1/"},
        )
        assert rejected.status_code == 422
        assert client.post(
            "/api/ingest",
            headers=headers,
            json={"target": "one", "latency_ms": 10},
        ).status_code == 200
        assert client.post(
            "/api/ingest",
            headers=headers,
            json={"target": "two", "latency_ms": 10},
        ).status_code == 429


def test_restored_targets_count_toward_target_limit(api_env):
    app_module, client = api_env
    app_module.MAX_TARGETS = 1
    app_module.target_state["restored-target"] = {"target": "restored-target"}
    with client:
        token = _login(client)
        response = client.post(
            "/api/ingest",
            headers={"Authorization": f"Bearer {token}"},
            json={"target": "new-target", "latency_ms": 10},
        )
        assert response.status_code == 429


def test_repeated_incident_only_runs_analysis_and_persistence_once(api_env):
    app_module, client = api_env
    with client:
        token = _login(client)
        headers = {"Authorization": f"Bearer {token}"}
        payload = {"target": "router", "latency_ms": 200, "error_rate": 0.5}
        assert client.post("/api/ingest", headers=headers, json=payload).status_code == 200
        second = client.post("/api/ingest", headers=headers, json=payload)
        assert second.status_code == 200
        assert second.json()["incident_suppressed"] is True
        app_module.analyze_incident_with_source.assert_awaited_once()
        app_module.persist_incident.assert_awaited_once()


def test_clear_incidents_clears_memory_without_deleting_supabase(api_env):
    app_module, client = api_env
    with client:
        token = _login(client)
        app_module.incidents.append({"target": "router"})
        response = client.delete(
            "/api/incidents",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert response.status_code == 200
        assert response.json()["cleared"] == 1
        assert response.json()["scope"] == "memory_only"
        assert len(app_module.incidents) == 0


def test_cors_configuration_rejects_wildcard(api_env, monkeypatch):
    app_module, _ = api_env
    monkeypatch.setattr(app_module, "ALLOWED_ORIGINS", ["https://dashboard.example"])
    app_module.validate_auth_configuration()
    monkeypatch.setattr(app_module, "ALLOWED_ORIGINS", ["*"])
    with pytest.raises(RuntimeError, match="wildcard"):
        app_module.validate_auth_configuration()


def test_restore_uses_newest_incident_per_target_and_warming_status(api_env):
    app_module, client = api_env
    older = {
        "target": "router",
        "latency_ms": 500,
        "error_rate": 0.5,
        "z_score": 4,
        "timestamp": "2026-01-01T00:00:00+00:00",
    }
    newer = {**older, "latency_ms": 80, "timestamp": "2026-01-02T00:00:00+00:00"}
    app_module.fetch_recent_incidents.return_value = {
        "configured": True,
        "incidents": [newer, older],
    }
    with client:
        restored = app_module.target_state["router"]
        assert restored["last_latency_ms"] == 80
        assert restored["status"] == "warming_up"
        assert len(app_module.incidents) == 2


def test_tcp_probe_closes_socket(api_env, monkeypatch):
    app_module, _ = api_env
    connection = MagicMock()
    monkeypatch.setattr(app_module.socket, "create_connection", lambda *_args, **_kwargs: connection)
    latency, error = asyncio.run(app_module._tcp_probe("127.0.0.1", 443))
    assert latency >= 0
    assert error == 0
    connection.__enter__.assert_called_once()
    connection.__exit__.assert_called_once()


def _mock_public_dns(monkeypatch, address="8.8.8.8"):
    monkeypatch.setattr(
        main.socket,
        "getaddrinfo",
        lambda host, port, **_kwargs: [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, port))
        ],
    )


def _auth_headers(client):
    return {"Authorization": f"Bearer {_login(client)}"}


def test_add_list_remove_and_restore_user_target(api_env, monkeypatch):
    app_module, client = api_env
    _mock_public_dns(monkeypatch)
    with client:
        headers = _auth_headers(client)
        added = client.post(
            "/api/targets",
            headers=headers,
            json={"name": "public-site", "address": "https://example.com/health"},
        )
        assert added.status_code == 201
        assert added.json()["target"]["user_added"] is True
        listed = client.get("/api/targets", headers=headers).json()["targets"][0]
        assert listed["user_added"] is True
        assert listed["address"] == "https://example.com/health"
        saved = app_module.auth_db.execute(
            "select name, address from user_targets"
        ).fetchone()
        assert tuple(saved) == ("public-site", "https://example.com/health")

    app_module.added_targets.clear()
    app_module.target_state.clear()
    with TestClient(app_module.app) as restarted:
        restored = restarted.get("/api/targets", headers=_auth_headers(restarted))
        assert restored.status_code == 200
        assert restored.json()["targets"][0]["target"] == "public-site"
        assert restored.json()["targets"][0]["user_added"] is True
        removed = restarted.delete("/api/targets/public-site", headers=_auth_headers(restarted))
        assert removed.status_code == 200
        assert removed.json() == {"removed": "public-site"}
        assert app_module.auth_db.execute("select count(*) from user_targets").fetchone()[0] == 0


def test_add_target_rejects_duplicate_and_enforces_max_targets(api_env, monkeypatch):
    app_module, client = api_env
    _mock_public_dns(monkeypatch)
    with client:
        headers = _auth_headers(client)
        body = {"name": "first", "address": "example.com:443"}
        assert client.post("/api/targets", headers=headers, json=body).status_code == 201
        assert client.post("/api/targets", headers=headers, json=body).status_code == 409
        app_module.MAX_TARGETS = 1
        blocked = client.post(
            "/api/targets",
            headers=headers,
            json={"name": "second", "address": "https://other.example"},
        )
        assert blocked.status_code == 429


def test_user_added_target_cap_and_add_rate_limit(api_env, monkeypatch):
    app_module, client = api_env
    _mock_public_dns(monkeypatch)
    app_module.MAX_USER_ADDED_TARGETS = 1
    app_module.TARGET_ADD_RATE_LIMIT = 5
    with client:
        headers = _auth_headers(client)
        assert client.post(
            "/api/targets",
            headers=headers,
            json={"name": "first", "address": "example.com:443"},
        ).status_code == 201
        capped = client.post(
            "/api/targets",
            headers=headers,
            json={"name": "second", "address": "other.example:443"},
        )
        assert capped.status_code == 429

    app_module.added_targets.clear()
    app_module.target_state.clear()
    app_module.auth_db.execute("delete from user_targets")
    app_module.auth_db.commit()
    app_module.target_add_attempts.clear()
    app_module.MAX_USER_ADDED_TARGETS = 2
    app_module.TARGET_ADD_RATE_LIMIT = 1
    with TestClient(app_module.app) as rate_limited:
        headers = _auth_headers(rate_limited)
        assert rate_limited.post(
            "/api/targets",
            headers=headers,
            json={"name": "one", "address": "example.com:443"},
        ).status_code == 201
        assert rate_limited.post(
            "/api/targets",
            headers=headers,
            json={"name": "two", "address": "other.example:443"},
        ).status_code == 429


@pytest.mark.parametrize(
    "address",
    [
        "http://localhost",
        "http://127.0.0.1",
        "http://10.0.0.1",
        "http://172.16.0.1",
        "http://192.168.1.1",
        "http://169.254.169.254",
        "http://[::1]",
        "http://[fc00::1]",
        "http://[fe80::1]",
        "http://[fd00:ec2::254]",
        "http://metadata.google.internal",
    ],
)
def test_add_target_rejects_local_private_and_metadata_addresses(api_env, address):
    _, client = api_env
    with client:
        response = client.post(
            "/api/targets",
            headers=_auth_headers(client),
            json={"name": "blocked-site", "address": address},
        )
        assert response.status_code == 422


def test_add_target_rejects_hostname_resolving_to_private_ip(api_env, monkeypatch):
    app_module, client = api_env
    _mock_public_dns(monkeypatch, "10.0.0.1")
    with client:
        response = client.post(
            "/api/targets",
            headers=_auth_headers(client),
            json={"name": "private-dns", "address": "https://private.example"},
        )
        assert response.status_code == 422
        assert "public IP" in response.json()["detail"]
        assert app_module.auth_db.execute("select count(*) from user_targets").fetchone()[0] == 0


@pytest.mark.parametrize(
    ("name", "address"),
    [
        ("bad name", "https://example.com"),
        (".", "https://example.com"),
        ("x" * 61, "https://example.com"),
        ("bad-scheme", "ftp://example.com"),
        ("missing-port", "example.com"),
        ("zero-port", "https://example.com:0"),
        ("large-port", "example.com:65536"),
    ],
)
def test_add_target_validates_name_scheme_and_port(api_env, name, address):
    _, client = api_env
    with client:
        response = client.post(
            "/api/targets",
            headers=_auth_headers(client),
            json={"name": name, "address": address},
        )
        assert response.status_code == 422


def test_target_url_defaults_ports_and_tcp_address_stays_tcp(api_env):
    app_module, _ = api_env
    https_target = app_module.parse_user_target("https-site", "https://example.com/health")
    http_target = app_module.parse_user_target("http-site", "http://example.com/health")
    tcp_target = app_module.parse_user_target("tcp-site", "example.com:80")
    assert https_target["port"] == 443
    assert http_target["port"] == 80
    assert tcp_target["port"] == 80
    assert tcp_target["scheme"] == "tcp"
    assert tcp_target["address"] == "example.com:80"


def test_user_target_is_re_resolved_before_probe_to_prevent_dns_rebinding(api_env, monkeypatch):
    app_module, client = api_env
    answers = iter(("8.8.8.8", "127.0.0.1"))

    def changing_dns(_host, port, **_kwargs):
        answer = next(answers)
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (answer, port))]

    monkeypatch.setattr(app_module.socket, "getaddrinfo", changing_dns)
    connect = AsyncMock(side_effect=AssertionError("must not connect to a private DNS answer"))
    monkeypatch.setattr(app_module.asyncio, "open_connection", connect)
    with client:
        response = client.post(
            "/api/targets",
            headers=_auth_headers(client),
            json={"name": "rebound", "address": "https://rebound.example"},
        )
        assert response.status_code == 201
    latency, error_rate, http_status = asyncio.run(
        app_module._probe_user_target(app_module.added_targets["rebound"])
    )
    assert latency >= 0
    assert error_rate == 1
    assert http_status is None
    connect.assert_not_awaited()


def test_http_target_probe_uses_status_and_does_not_follow_redirects(api_env, monkeypatch):
    app_module, _ = api_env
    target = app_module.parse_user_target("site", "https://example.com/health?ready=1")
    request_bytes = []

    class FakeReader:
        async def readline(self):
            return b"HTTP/1.1 302 Found\r\n"

    class FakeWriter:
        def write(self, data):
            request_bytes.append(data)

        async def drain(self):
            return None

        def close(self):
            return None

        async def wait_closed(self):
            return None

    connect = AsyncMock(return_value=(FakeReader(), FakeWriter()))
    monkeypatch.setattr(app_module.asyncio, "open_connection", connect)
    status = asyncio.run(app_module._http_request(target, "8.8.8.8"))
    assert status == 302
    assert connect.await_count == 1
    assert b"GET /health?ready=1 HTTP/1.1" in request_bytes[0]
    assert b"Host: example.com" in request_bytes[0]


def test_http_target_probe_marks_server_error_unhealthy(api_env, monkeypatch):
    app_module, _ = api_env
    _mock_public_dns(monkeypatch)
    target = app_module.parse_user_target("site", "https://example.com")
    monkeypatch.setattr(app_module, "_http_request", AsyncMock(return_value=503))
    latency, error_rate, http_status = asyncio.run(app_module._probe_user_target(target))
    assert latency >= 0
    assert error_rate == 1
    assert http_status == 503


def test_http_target_probe_retries_next_resolved_public_address(api_env, monkeypatch):
    app_module, _ = api_env
    addresses = ["2001:4860:4860::8888", "8.8.8.8"]
    monkeypatch.setattr(app_module, "resolve_public_addresses", lambda _host, _port: addresses)
    attempted = []

    async def fail_first_then_respond(_target, ip):
        attempted.append(ip)
        if len(attempted) == 1:
            raise OSError("address is unreachable")
        return 200

    monkeypatch.setattr(app_module, "_http_request", fail_first_then_respond)
    target = app_module.parse_user_target("site", "https://example.com")
    latency, error_rate, http_status = asyncio.run(app_module._probe_user_target(target))
    assert attempted == addresses
    assert latency >= 0
    assert error_rate == 0
    assert http_status == 200


def test_http_target_probe_respects_timeout(api_env, monkeypatch):
    app_module, _ = api_env
    _mock_public_dns(monkeypatch)
    target = app_module.parse_user_target("site", "https://example.com")

    async def delayed_response(_target, _ip):
        await asyncio.sleep(1)
        return 200

    monkeypatch.setattr(app_module, "_http_request", delayed_response)
    started = time.perf_counter()
    latency, error_rate, http_status = asyncio.run(
        app_module._probe_user_target(target, timeout=0.02)
    )
    assert time.perf_counter() - started < 0.5
    assert latency >= 0
    assert error_rate == 1
    assert http_status is None


def test_autoprobe_continues_after_one_target_error(api_env, monkeypatch):
    app_module, _ = api_env
    monkeypatch.setattr(
        app_module,
        "AUTOPROBE_TARGETS",
        (("first", "host-a", 1), ("second", "host-b", 2)),
    )
    monkeypatch.setattr(
        app_module,
        "_tcp_probe",
        AsyncMock(side_effect=[RuntimeError("probe failed"), (20.0, 0.0)]),
    )
    ingest_mock = AsyncMock()
    monkeypatch.setattr(app_module, "ingest", ingest_mock)
    monkeypatch.setattr(
        app_module.asyncio,
        "sleep",
        AsyncMock(side_effect=asyncio.CancelledError),
    )
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(app_module._autoprobe_loop())
    ingest_mock.assert_awaited_once()
    assert ingest_mock.call_args.args[0].target == "second"


def test_autoprobe_includes_user_added_targets(api_env, monkeypatch):
    app_module, _ = api_env
    app_module.added_targets["site"] = app_module.parse_user_target("site", "https://example.com")
    monkeypatch.setattr(
        app_module,
        "_probe_user_target",
        AsyncMock(return_value=(25.0, 0.0, 204)),
    )
    ingest_mock = AsyncMock()
    monkeypatch.setattr(app_module, "ingest", ingest_mock)
    monkeypatch.setattr(
        app_module.asyncio,
        "sleep",
        AsyncMock(side_effect=asyncio.CancelledError),
    )
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(app_module._autoprobe_loop())
    assert any(call.args[0].target == "site" for call in ingest_mock.await_args_list)
    assert any(call.args[0].http_status == 204 for call in ingest_mock.await_args_list)
