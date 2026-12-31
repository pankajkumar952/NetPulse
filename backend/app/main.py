import logging
import os
import secrets
import hmac
import hashlib
import ipaddress
import re
import sqlite3
import asyncio
import socket
import ssl
import time
from collections import deque
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import quote, urlsplit

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.analyzer import analyze_incident_with_source
from app.chatbot import chat_with_assistant
from app.db import persist_incident, fetch_recent_incidents
from app.detector import detect_latency_anomaly
from app.recovery import RecoveryEngine

load_dotenv()

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)

cooldown = max(0, int(os.getenv("RECOVERY_COOLDOWN_SECONDS", "60")))
MAX_INCIDENTS = max(50, int(os.getenv("MAX_INCIDENTS", "200")))
MAX_TARGETS = max(1, int(os.getenv("MAX_TARGETS", "100")))

app = FastAPI(title="NetPulse AI", version="1.2.0")
ALLOWED_ORIGINS = [
    origin.strip().rstrip("/")
    for origin in os.getenv("ALLOWED_ORIGINS", "").split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

recovery = RecoveryEngine(cooldown_seconds=cooldown)
history: dict[str, deque[float]] = {}
target_state: dict[str, dict] = {}
added_targets: dict[str, dict] = {}
incidents: deque[dict] = deque(maxlen=MAX_INCIDENTS)
last_incident_at: dict[str, float] = {}
target_add_attempts: dict[str, deque[float]] = {}
MAX_USER_ADDED_TARGETS = min(MAX_TARGETS, 50)
TARGET_ADD_RATE_LIMIT = 5
TARGET_ADD_RATE_WINDOW_SECONDS = 60

AUTH_ENABLED = os.getenv("AUTH_ENABLED", "true").strip().lower() in ("1", "true", "yes")
AUTH_USERNAME = os.getenv("AUTH_USERNAME", "admin").strip()
AUTH_PASSWORD = os.getenv("AUTH_PASSWORD", "").strip()
ALLOW_REGISTRATION = os.getenv("ALLOW_REGISTRATION", "false").strip().lower() in ("1", "true", "yes")
SESSION_TTL_SECONDS = max(60, int(os.getenv("SESSION_TTL_SECONDS", "3600")))
LOGIN_RATE_LIMIT = max(1, int(os.getenv("LOGIN_RATE_LIMIT", "5")))
LOGIN_RATE_WINDOW_SECONDS = max(1, int(os.getenv("LOGIN_RATE_WINDOW_SECONDS", "60")))
INCIDENT_COOLDOWN_SECONDS = max(
    1, int(os.getenv("INCIDENT_COOLDOWN_SECONDS", str(max(cooldown, 60))))
)
AUTH_DB = os.getenv("AUTH_DB_PATH", str(Path(__file__).resolve().parents[1] / "data" / "users.sqlite")).strip()
auth_sessions: dict[str, tuple[str, float]] = {}
login_attempts: dict[str, deque[float]] = {}


def init_auth_db() -> sqlite3.Connection:
    db_path = Path(AUTH_DB)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute(
        "create table if not exists users "
        "(id integer primary key autoincrement, "
        "username text not null unique, "
        "password_hash text not null, "
        "created_at text not null)"
    )
    conn.execute(
        "create table if not exists user_targets "
        "(name text primary key, address text not null, created_at text not null)"
    )
    conn.commit()
    return conn


auth_db = init_auth_db()


def hash_password(password: str, salt_hex: str | None = None) -> str:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return f"{salt.hex()}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, expected_hex = stored_hash.split("$", 1)
        actual = hash_password(password, salt_hex).split("$", 1)[1]
        return hmac.compare_digest(actual, expected_hex)
    except (ValueError, TypeError):
        return False


def get_client_ip(request: Request) -> str:
    client = request.client.host if request.client else "unknown"
    if os.getenv("RENDER", "").strip().lower() != "true":
        return client

    forwarded_ip = request.headers.get("cf-connecting-ip", "").strip()
    try:
        return str(ipaddress.ip_address(forwarded_ip))
    except ValueError:
        return client


def get_user(username: str) -> sqlite3.Row | None:
    return auth_db.execute(
        "select username, password_hash from users where lower(username) = lower(?)",
        (username,),
    ).fetchone()


FRONTEND_INDEX = Path(__file__).resolve().parents[2] / "frontend" / "index.html"
FRONTEND_DIR = FRONTEND_INDEX.parent
ASSETS_DIR = FRONTEND_DIR / "assets"
if ASSETS_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=ASSETS_DIR), name="assets")

AUTOPROBE_ENABLED = os.getenv("AUTOPROBE_ENABLED", "true").strip().lower() in ("1", "true", "yes")
AUTOPROBE_INTERVAL = max(1.0, float(os.getenv("AUTOPROBE_INTERVAL", "5")))
AUTOPROBE_TARGETS: tuple[tuple[str, str, int], ...] = ()
autoprobe_task: asyncio.Task | None = None


def parse_autoprobe_targets(raw: str) -> tuple[tuple[str, str, int], ...]:
    result: list[tuple[str, str, int]] = []
    for entry in raw.split(","):
        if not entry.strip():
            continue
        try:
            name, address = entry.strip().split("=", 1)
            host, port_text = address.rsplit(":", 1)
            port = int(port_text)
        except ValueError as exc:
            raise RuntimeError("AUTOPROBE_TARGETS must use name=host:port entries separated by commas") from exc
        name, host = name.strip(), host.strip().strip("[]")
        if not name or not host or not 1 <= port <= 65535:
            raise RuntimeError("AUTOPROBE_TARGETS contains an invalid name, host, or port")
        result.append((name, host, port))
    if len(result) > MAX_TARGETS:
        raise RuntimeError(f"AUTOPROBE_TARGETS cannot exceed MAX_TARGETS={MAX_TARGETS}")
    if len({item[0] for item in result}) != len(result):
        raise RuntimeError("AUTOPROBE_TARGETS target names must be unique")
    return tuple(result)


AUTOPROBE_TARGETS = parse_autoprobe_targets(
    os.getenv(
        "AUTOPROBE_TARGETS",
        "dns-cloudflare=1.1.1.1:443,dns-google=8.8.8.8:443",
    )
)


class ProbePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target: str = Field(..., min_length=1, max_length=120)
    latency_ms: float = Field(..., ge=0.0, allow_inf_nan=False)
    error_rate: float = Field(default=0.0, ge=0.0, le=1.0, allow_inf_nan=False)
    http_status: int | None = Field(default=None, ge=100, le=599)
    dry_run: bool = True

    @field_validator("target")
    @classmethod
    def clean_target(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("target must not be blank")
        return cleaned


class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=120)
    password: str = Field(..., min_length=1, max_length=200)


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=40)
    password: str = Field(..., min_length=8, max_length=200)

    @field_validator("username")
    @classmethod
    def valid_username(cls, v: str) -> str:
        cleaned = v.strip()
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", cleaned):
            raise ValueError("Username may contain letters, numbers, dots, underscores, and hyphens")
        return cleaned


class TargetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(..., min_length=1, max_length=60)
    address: str = Field(..., min_length=1, max_length=2048)

    @field_validator("name")
    @classmethod
    def valid_target_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not re.fullmatch(r"(?=.*[A-Za-z0-9])[A-Za-z0-9._-]{1,60}", cleaned):
            raise ValueError("Name must contain only letters, numbers, dots, dashes, or underscores")
        return cleaned

    @field_validator("address")
    @classmethod
    def clean_address(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or any(ord(char) < 32 or char == "\\" for char in cleaned):
            raise ValueError("Enter a valid HTTP(S) URL or host:port")
        return cleaned


class TargetAddressError(ValueError):
    pass


def parse_user_target(name: str, address: str) -> dict:
    has_scheme = "://" in address
    parsed = urlsplit(address if has_scheme else f"//{address}")
    if has_scheme:
        scheme = parsed.scheme.lower()
        if scheme not in {"http", "https"}:
            raise TargetAddressError("Only http and https URLs are allowed")
        if parsed.username is not None or parsed.password is not None or parsed.fragment:
            raise TargetAddressError("URL credentials and fragments are not allowed")
        default_port = 443 if scheme == "https" else 80
        path = parsed.path or "/"
        query = parsed.query
    else:
        scheme = ""
        default_port = None
        path = "/"
        query = ""
        if parsed.path or parsed.query or parsed.fragment:
            raise TargetAddressError("TCP targets must use host:port without a path")

    try:
        host = parsed.hostname
        port = parsed.port
    except ValueError as exc:
        raise TargetAddressError("Enter a valid host and port") from exc
    if not parsed.netloc or not host:
        raise TargetAddressError("Enter a valid HTTP(S) URL or host:port")
    if not has_scheme and port is None:
        raise TargetAddressError("Plain host targets must include a port")
    if port is None:
        port = default_port
    if port is None or not 1 <= port <= 65535:
        raise TargetAddressError("Port must be between 1 and 65535")
    if not has_scheme:
        scheme = "tcp"

    if "%" in host:
        raise TargetAddressError("Scoped IP addresses are not allowed")
    try:
        ip_host = ipaddress.ip_address(host)
        normalized_host = str(ip_host)
    except ValueError:
        try:
            normalized_host = host.rstrip(".").encode("idna").decode("ascii").lower()
        except UnicodeError as exc:
            raise TargetAddressError("Enter a valid hostname") from exc
        if not normalized_host or len(normalized_host) > 253 or any(
            not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?", label)
            for label in normalized_host.split(".")
        ):
            raise TargetAddressError("Enter a valid hostname")

    if normalized_host == "localhost" or normalized_host.endswith((".localhost", ".local", ".internal")):
        raise TargetAddressError("Local and internal hostnames are not allowed")

    if ":" in normalized_host:
        netloc = f"[{normalized_host}]"
    else:
        netloc = normalized_host
    if not has_scheme or port != (443 if scheme == "https" else 80):
        netloc = f"{netloc}:{port}"
    canonical = f"{scheme}://{netloc}{path}"
    if query:
        canonical += f"?{query}"
    return {
        "name": name,
        "address": canonical if has_scheme else netloc,
        "host": normalized_host,
        "port": port,
        "scheme": scheme,
        "path": path,
        "query": query,
    }


def resolve_public_addresses(host: str, port: int) -> list[str]:
    try:
        literal = ipaddress.ip_address(host)
    except ValueError:
        literal = None
    if literal is not None:
        address = literal.ipv4_mapped if isinstance(literal, ipaddress.IPv6Address) else literal
        if address is None or not address.is_global:
            raise TargetAddressError("Target must resolve to a public IP address")
        return [str(address)]

    try:
        results = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise TargetAddressError("Hostname could not be resolved") from exc
    addresses = []
    for result in results:
        try:
            parsed_ip = ipaddress.ip_address(result[4][0].split("%", 1)[0])
        except ValueError as exc:
            raise TargetAddressError("Hostname resolved to an invalid IP address") from exc
        if isinstance(parsed_ip, ipaddress.IPv6Address) and parsed_ip.ipv4_mapped:
            parsed_ip = parsed_ip.ipv4_mapped
        if not parsed_ip.is_global:
            raise TargetAddressError("Target must resolve only to public IP addresses")
        normalized = str(parsed_ip)
        if normalized not in addresses:
            addresses.append(normalized)
    if not addresses:
        raise TargetAddressError("Hostname did not resolve to an IP address")
    return addresses


def active_target_names() -> set[str]:
    names = {name.casefold() for name, _, _ in AUTOPROBE_TARGETS}
    names.update(name.casefold() for name in target_state)
    names.update(name.casefold() for name in added_targets)
    return names


def load_user_targets() -> dict[str, dict]:
    loaded: dict[str, dict] = {}
    existing = {name.casefold() for name, _, _ in AUTOPROBE_TARGETS}
    rows = auth_db.execute("select name, address from user_targets order by created_at").fetchall()
    for row in rows:
        config = parse_user_target(row["name"], row["address"])
        if config["name"].casefold() in existing:
            raise RuntimeError("Stored user target conflicts with a configured target name")
        existing.add(config["name"].casefold())
        loaded[config["name"]] = config
    if len(loaded) > MAX_USER_ADDED_TARGETS:
        raise RuntimeError("Stored user targets exceed MAX_USER_ADDED_TARGETS")
    if len(existing) > MAX_TARGETS:
        raise RuntimeError("Configured and stored targets exceed MAX_TARGETS")
    return loaded


def enforce_target_add_rate_limit(authorization: str | None) -> None:
    token = authorization[7:].strip() if authorization and authorization.startswith("Bearer ") else "anonymous"
    session = auth_sessions.get(token)
    rate_key = session[0] if session else token
    now = time.monotonic()
    for existing_token, existing_attempts in list(target_add_attempts.items()):
        while existing_attempts and now - existing_attempts[0] >= TARGET_ADD_RATE_WINDOW_SECONDS:
            existing_attempts.popleft()
        if not existing_attempts:
            target_add_attempts.pop(existing_token, None)
    attempts = target_add_attempts.setdefault(rate_key, deque())
    if len(attempts) >= TARGET_ADD_RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Too many add attempts. Try again later.")
    attempts.append(now)


async def _tcp_probe(host: str, port: int, timeout: float = 2.0) -> tuple[float, float]:
    started = time.perf_counter()

    def connect_and_close() -> None:
        with socket.create_connection((host, port), timeout=timeout):
            return

    try:
        await asyncio.wait_for(asyncio.to_thread(connect_and_close), timeout=timeout + 1)
        latency = round((time.perf_counter() - started) * 1000.0, 2)
        return latency, 0.0
    except (OSError, asyncio.TimeoutError):
        return 2000.0, 1.0


async def _http_request(target: dict, ip: str) -> int:
    use_tls = target["scheme"] == "https"
    context = ssl.create_default_context() if use_tls else None
    reader, writer = await asyncio.open_connection(
        ip,
        target["port"],
        ssl=context,
        server_hostname=target["host"] if use_tls else None,
    )
    host_header = f"[{target['host']}]" if ":" in target["host"] else target["host"]
    default_port = 443 if use_tls else 80
    if target["port"] != default_port:
        host_header = f"{host_header}:{target['port']}"
    request_path = quote(target["path"], safe="/%:@!$&'()*+,;=-._~")
    if target["query"]:
        request_path += "?" + quote(target["query"], safe="=&?/:;+,%@!$'()*-._~")
    try:
        request = (
            f"GET {request_path} HTTP/1.1\r\n"
            f"Host: {host_header}\r\n"
            "User-Agent: NetPulse-AI/1.0\r\n"
            "Accept: */*\r\n"
            "Connection: close\r\n\r\n"
        )
        writer.write(request.encode("ascii"))
        await writer.drain()
        status_line = await reader.readline()
        parts = status_line.decode("latin-1").split(" ", 2)
        if len(parts) < 2 or not parts[0].startswith("HTTP/"):
            return 0
        try:
            return int(parts[1])
        except ValueError:
            return 0
    finally:
        writer.close()
        await writer.wait_closed()


async def _probe_user_target(
    target: dict, timeout: float = 5.0
) -> tuple[float, float, int | None]:
    started = time.perf_counter()
    loop = asyncio.get_running_loop()
    deadline = loop.time() + timeout
    try:
        remaining = deadline - loop.time()
        if remaining <= 0:
            raise asyncio.TimeoutError
        addresses = await asyncio.wait_for(
            asyncio.to_thread(resolve_public_addresses, target["host"], target["port"]),
            timeout=remaining,
        )
        last_error: OSError | ssl.SSLError | asyncio.TimeoutError | None = None
        for ip in addresses:
            remaining = deadline - loop.time()
            if remaining <= 0:
                raise asyncio.TimeoutError
            try:
                if target["scheme"] in {"http", "https"}:
                    status = await asyncio.wait_for(_http_request(target, ip), timeout=remaining)
                    http_status = status if 100 <= status <= 599 else None
                    error_rate = 0.0 if 200 <= status < 400 else 1.0
                    return round((time.perf_counter() - started) * 1000.0, 2), error_rate, http_status

                def connect_and_close() -> None:
                    with socket.create_connection((ip, target["port"]), timeout=remaining):
                        return

                await asyncio.wait_for(asyncio.to_thread(connect_and_close), timeout=remaining)
                return round((time.perf_counter() - started) * 1000.0, 2), 0.0, None
            except (OSError, ssl.SSLError, asyncio.TimeoutError) as exc:
                last_error = exc
        if last_error is not None:
            raise last_error
        raise OSError("No reachable public address found")
    except TargetAddressError as exc:
        logging.getLogger("netpulse.autoprobe").warning(
            "Blocked target %s during probe: %s", target["name"], exc
        )
        return round((time.perf_counter() - started) * 1000.0, 2), 1.0, None
    except (OSError, ssl.SSLError, asyncio.TimeoutError):
        return round((time.perf_counter() - started) * 1000.0, 2), 1.0, None


async def _autoprobe_loop() -> None:
    logging.getLogger("netpulse.autoprobe").info("Autoprobes enabled")
    while True:
        for target, host, port in AUTOPROBE_TARGETS:
            try:
                latency, error_rate = await _tcp_probe(host, port)
                await ingest(
                    ProbePayload(
                        target=target,
                        latency_ms=latency,
                        error_rate=error_rate,
                        dry_run=True,
                    ),
                    None,
                )
            except Exception:
                logging.getLogger("netpulse.autoprobe").exception("Probe cycle failed for target %s", target)
        for target in list(added_targets.values()):
            try:
                latency, error_rate, http_status = await _probe_user_target(target)
                await ingest(
                    ProbePayload(
                        target=target["name"],
                        latency_ms=latency,
                        error_rate=error_rate,
                        http_status=http_status,
                        dry_run=True,
                    ),
                    None,
                )
            except Exception:
                logging.getLogger("netpulse.autoprobe").exception(
                    "Probe cycle failed for target %s", target["name"]
                )
        await asyncio.sleep(AUTOPROBE_INTERVAL)


def validate_auth_configuration() -> None:
    if "*" in ALLOWED_ORIGINS:
        raise RuntimeError("ALLOWED_ORIGINS must list explicit origins; wildcard is not allowed")
    for origin in ALLOWED_ORIGINS:
        parsed_origin = urlsplit(origin)
        if (
            parsed_origin.scheme not in {"http", "https"}
            or not parsed_origin.netloc
            or parsed_origin.path
            or parsed_origin.query
            or parsed_origin.fragment
        ):
            raise RuntimeError(f"ALLOWED_ORIGINS contains an invalid origin: {origin}")
    if not AUTH_ENABLED:
        return
    if not AUTH_USERNAME or not AUTH_PASSWORD:
        raise RuntimeError("AUTH_ENABLED=true requires AUTH_USERNAME and AUTH_PASSWORD")
    if AUTH_PASSWORD.lower() in {"netpulse", "change-this-password"}:
        raise RuntimeError("AUTH_PASSWORD must be a strong, non-placeholder value when AUTH_ENABLED=true")


def provision_admin_user() -> None:
    with auth_db:
        auth_db.execute(
            "insert into users(username, password_hash, created_at) values (?, ?, ?) "
            "on conflict(username) do update set password_hash=excluded.password_hash",
            (AUTH_USERNAME, hash_password(AUTH_PASSWORD), datetime.now(timezone.utc).isoformat()),
        )


@app.on_event("startup")
async def restore_and_start_services() -> None:
    global autoprobe_task
    validate_auth_configuration()
    if AUTH_ENABLED:
        provision_admin_user()
    added_targets.clear()
    added_targets.update(load_user_targets())
    for target in added_targets.values():
        target_state.setdefault(target["name"], {
            "target": target["name"],
            "last_latency_ms": 0.0,
            "last_error_rate": 0.0,
            "last_http_status": None,
            "samples": 0,
            "z_score": 0.0,
            "status": "warming_up",
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "cooldown_remaining_s": 0,
        })

    persisted = await fetch_recent_incidents(limit=MAX_INCIDENTS)
    for item in reversed(persisted["incidents"]):
        if len(incidents) < MAX_INCIDENTS:
            incidents.append(item)

    for item in persisted["incidents"]:
        if item["target"] not in target_state and len(target_state) >= MAX_TARGETS:
            continue
        target_state.setdefault(item["target"], {
            "target": item["target"],
            "last_latency_ms": item["latency_ms"],
            "last_error_rate": item["error_rate"],
            "samples": 1,
            "z_score": item["z_score"],
            "status": "warming_up",
            "updated_at": item["timestamp"],
            "cooldown_remaining_s": 0,
        })

    if AUTOPROBE_ENABLED:
        autoprobe_task = asyncio.create_task(_autoprobe_loop())


@app.on_event("shutdown")
async def stop_services() -> None:
    global autoprobe_task
    if autoprobe_task:
        autoprobe_task.cancel()
        try:
            await autoprobe_task
        except asyncio.CancelledError:
            pass


def require_auth(authorization: str | None = Header(default=None)) -> None:
    if not AUTH_ENABLED:
        return
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authentication required")
    token = authorization[7:].strip()
    session = auth_sessions.get(token)
    if session is None:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    _, expires_at = session
    if expires_at <= time.time():
        auth_sessions.pop(token, None)
        raise HTTPException(status_code=401, detail="Session expired")


@app.get("/")
def root():
    if FRONTEND_INDEX.is_file():
        return FileResponse(FRONTEND_INDEX)
    return {"service": "netpulse-ai", "version": app.version, "docs": "/docs"}


@app.get("/api/config")
def public_config():
    return {
        "auth_enabled": AUTH_ENABLED,
        "allow_registration": ALLOW_REGISTRATION and AUTH_ENABLED,
    }


@app.post("/api/auth/login")
def login(payload: LoginRequest, request: Request):
    now_epoch = time.time()
    for token, (_, expires_at) in list(auth_sessions.items()):
        if expires_at <= now_epoch:
            auth_sessions.pop(token, None)

    client_ip = get_client_ip(request)
    now = time.monotonic()
    stale_clients = [
        ip for ip, attempts in login_attempts.items()
        if not attempts or now - attempts[-1] >= LOGIN_RATE_WINDOW_SECONDS
    ]
    for ip in stale_clients:
        login_attempts.pop(ip, None)
    attempts = login_attempts.setdefault(client_ip, deque())
    while attempts and now - attempts[0] >= LOGIN_RATE_WINDOW_SECONDS:
        attempts.popleft()
    if len(attempts) >= LOGIN_RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Too many login attempts. Try again later.")

    user = get_user(payload.username)
    if user is None or not verify_password(payload.password, user["password_hash"]):
        attempts.append(now)
        raise HTTPException(status_code=401, detail="Invalid username or password")
    login_attempts.pop(client_ip, None)
    token = secrets.token_urlsafe(32)
    auth_sessions[token] = (user["username"], time.time() + SESSION_TTL_SECONDS)
    return {"access_token": token, "token_type": "bearer", "username": user["username"]}


@app.post("/api/auth/register")
def register(payload: RegisterRequest):
    if not AUTH_ENABLED or not ALLOW_REGISTRATION:
        raise HTTPException(status_code=403, detail="Public registration is disabled")
    if get_user(payload.username) is not None:
        raise HTTPException(status_code=409, detail="Username already exists")
    try:
        with auth_db:
            auth_db.execute(
                "insert into users(username, password_hash, created_at) values (?, ?, ?)",
                (
                    payload.username,
                    hash_password(payload.password),
                    datetime.now(timezone.utc).isoformat(),
                ),
            )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Username already exists")
    return {"registered": True, "username": payload.username}


@app.post("/api/auth/logout")
def logout(authorization: str | None = Header(default=None)):
    if authorization and authorization.startswith("Bearer "):
        auth_sessions.pop(authorization[7:].strip(), None)
    return {"logged_out": True}


@app.get("/api/auth/me")
def auth_me(authorization: str | None = Header(default=None)):
    if not AUTH_ENABLED:
        return {"authenticated": True, "username": "guest"}
    token = authorization[7:].strip() if authorization and authorization.startswith("Bearer ") else ""
    session = auth_sessions.get(token)
    if not session:
        raise HTTPException(status_code=401, detail="Invalid or expired session")
    username, expires_at = session
    if expires_at <= time.time():
        auth_sessions.pop(token, None)
        raise HTTPException(status_code=401, detail="Session expired")
    return {"authenticated": True, "username": username}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/metrics")
def get_metrics(_: None = Depends(require_auth)):
    status_counts = {"healthy": 0, "warming_up": 0, "degraded": 0}
    for t in target_state.values():
        s = t.get("status", "warming_up")
        status_counts[s] = status_counts.get(s, 0) + 1

    rec_counts = {"simulated": 0, "executed": 0, "skipped": 0, "failed": 0}
    for inc in incidents:
        rs = (inc.get("recovery") or {}).get("status")
        if rs in rec_counts:
            rec_counts[rs] += 1

    return {
        "total_targets": len(target_state),
        "target_status": status_counts,
        "total_incidents": len(incidents),
        "recoveries": rec_counts,
        "cooldown_s": cooldown,
        "groq_configured": bool(os.getenv("GROQ_API_KEY", "").strip()),
        "supabase_configured": bool(
            os.getenv("SUPABASE_URL", "").strip()
            and os.getenv("SUPABASE_SERVICE_KEY", "").strip()
        ),
        "autoprobe_enabled": AUTOPROBE_ENABLED,
    }


@app.get("/api/incidents")
def list_incidents(
    target: str | None = Query(default=None, max_length=120),
    limit: int = Query(default=50, ge=1, le=200),
    _: None = Depends(require_auth),
):
    items = list(incidents)
    if target:
        t_clean = target.strip()
        items = [i for i in items if i["target"] == t_clean]
    return {"incidents": items[-limit:][::-1], "total": len(items)}


@app.delete("/api/incidents")
def clear_incidents(_: None = Depends(require_auth)):
    cleared = len(incidents)
    incidents.clear()
    return {"cleared": cleared, "scope": "memory_only"}


@app.post("/api/recovery/reset/{target}")
def reset_recovery_cooldown(target: str, _: None = Depends(require_auth)):
    cleaned = target.strip()
    if not cleaned:
        raise HTTPException(status_code=400, detail="target must not be blank")
    was_set = recovery.reset_target(cleaned)
    return {"target": cleaned, "cooldown_cleared": was_set}


@app.get("/api/targets")
def list_targets(_: None = Depends(require_auth)):
    result = []
    user_target_lookup = {name.casefold(): target for name, target in added_targets.items()}
    for t in target_state.values():
        entry = dict(t)
        entry["cooldown_remaining_s"] = recovery.cooldown_remaining(t["target"])
        user_target = user_target_lookup.get(t["target"].casefold())
        entry["user_added"] = user_target is not None
        if user_target:
            entry["address"] = user_target["address"]
        result.append(entry)
    return {"targets": result}


@app.post("/api/targets", status_code=201)
async def add_target(
    payload: TargetCreate,
    authorization: str | None = Header(default=None),
    _: None = Depends(require_auth),
):
    enforce_target_add_rate_limit(authorization)
    if payload.name.casefold() in active_target_names():
        raise HTTPException(status_code=409, detail="A target with this name already exists")
    if len(added_targets) >= MAX_USER_ADDED_TARGETS:
        raise HTTPException(
            status_code=429,
            detail=f"Maximum user-added targets reached ({MAX_USER_ADDED_TARGETS})",
        )
    if len(active_target_names()) >= MAX_TARGETS:
        raise HTTPException(status_code=429, detail=f"Maximum monitored targets reached ({MAX_TARGETS})")

    try:
        target = parse_user_target(payload.name, payload.address)
        await asyncio.wait_for(
            asyncio.to_thread(resolve_public_addresses, target["host"], target["port"]),
            timeout=5.0,
        )
    except TargetAddressError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except asyncio.TimeoutError as exc:
        raise HTTPException(status_code=422, detail="Hostname lookup timed out") from exc

    if payload.name.casefold() in active_target_names():
        raise HTTPException(status_code=409, detail="A target with this name already exists")
    if len(added_targets) >= MAX_USER_ADDED_TARGETS:
        raise HTTPException(
            status_code=429,
            detail=f"Maximum user-added targets reached ({MAX_USER_ADDED_TARGETS})",
        )
    if len(active_target_names()) >= MAX_TARGETS:
        raise HTTPException(status_code=429, detail=f"Maximum monitored targets reached ({MAX_TARGETS})")

    try:
        with auth_db:
            auth_db.execute(
                "insert into user_targets(name, address, created_at) values (?, ?, ?)",
                (target["name"], target["address"], datetime.now(timezone.utc).isoformat()),
            )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(status_code=409, detail="A target with this name already exists") from exc

    added_targets[target["name"]] = target
    target_state[target["name"]] = {
        "target": target["name"],
        "last_latency_ms": 0.0,
        "last_error_rate": 0.0,
        "last_http_status": None,
        "samples": 0,
        "z_score": 0.0,
        "status": "warming_up",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "cooldown_remaining_s": 0,
    }
    return {
        "target": {
            "name": target["name"],
            "address": target["address"],
            "user_added": True,
        }
    }


@app.delete("/api/targets/{name}")
def remove_target(name: str, _: None = Depends(require_auth)):
    if not re.fullmatch(r"(?=.*[A-Za-z0-9])[A-Za-z0-9._-]{1,60}", name):
        raise HTTPException(status_code=422, detail="Invalid target name")
    stored_name = next(
        (target_name for target_name in added_targets if target_name.casefold() == name.casefold()),
        None,
    )
    if stored_name is None:
        if name.casefold() in {target.casefold() for target, _, _ in AUTOPROBE_TARGETS}:
            raise HTTPException(status_code=409, detail="Environment-configured targets cannot be removed here")
        raise HTTPException(status_code=404, detail="User-added target not found")

    with auth_db:
        auth_db.execute("delete from user_targets where name = ?", (stored_name,))
    added_targets.pop(stored_name)
    target_state.pop(stored_name, None)
    history.pop(stored_name, None)
    last_incident_at.pop(stored_name, None)
    recovery.reset_target(stored_name)
    return {"removed": stored_name}


@app.post("/api/ingest")
async def ingest(payload: ProbePayload, _: None = Depends(require_auth)):
    active_names = active_target_names()
    if payload.target.casefold() not in active_names and len(active_names) >= MAX_TARGETS:
        raise HTTPException(status_code=429, detail=f"Maximum monitored targets reached ({MAX_TARGETS})")
    bucket = history.setdefault(payload.target, deque(maxlen=50))
    anomaly = detect_latency_anomaly(bucket, payload.latency_ms)
    bucket.append(payload.latency_ms)

    recovery_result = None
    analysis = None
    analysis_source = None
    db_result = None
    is_incident = anomaly["is_anomaly"] or payload.error_rate >= 0.2

    now_iso = datetime.now(timezone.utc).isoformat()
    state_status = (
        "degraded"
        if is_incident
        else ("warming_up" if anomaly.get("reason") == "warming_up" else "healthy")
    )
    target_state[payload.target] = {
        "target": payload.target,
        "last_latency_ms": round(payload.latency_ms, 2),
        "last_error_rate": round(payload.error_rate, 3),
        "last_http_status": payload.http_status,
        "samples": len(bucket),
        "z_score": anomaly["z_score"],
        "status": state_status,
        "updated_at": now_iso,
    }

    if is_incident:
        last_incident = last_incident_at.get(payload.target)
        if last_incident is not None and time.monotonic() - last_incident < INCIDENT_COOLDOWN_SECONDS:
            remaining = max(
                1,
                int(INCIDENT_COOLDOWN_SECONDS - (time.monotonic() - last_incident)),
            )
            recovery_result = {
                "status": "skipped",
                "reason": f"incident_cooldown_active ({remaining}s left)",
                "target": payload.target,
            }
            return {
                "target": payload.target,
                "anomaly": anomaly,
                "analysis": None,
                "analysis_source": None,
                "recovery": recovery_result,
                "db": None,
                "incident_suppressed": True,
            }

        last_incident_at[payload.target] = time.monotonic()
        analysis, analysis_source = await analyze_incident_with_source(
            target=payload.target,
            latency_ms=payload.latency_ms,
            error_rate=payload.error_rate,
            z_score=anomaly["z_score"],
        )
        recovery_result = await recovery.trigger(
            target=payload.target,
            dry_run=True,
        )
        record = {
            "timestamp": now_iso,
            "target": payload.target,
            "latency_ms": round(payload.latency_ms, 2),
            "error_rate": round(payload.error_rate, 3),
            "z_score": anomaly["z_score"],
            "analysis": analysis,
            "analysis_source": analysis_source,
            "recovery": recovery_result,
        }
        db_result = await persist_incident(record)
        record["db"] = db_result
        incidents.append(record)

    return {
        "target": payload.target,
        "anomaly": anomaly,
        "analysis": analysis,
        "analysis_source": analysis_source,
        "recovery": recovery_result,
        "db": db_result,
    }


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500)

    @field_validator("message")
    @classmethod
    def clean_message(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            raise ValueError("message must not be blank")
        return cleaned


@app.post("/api/chat")
async def chat_endpoint(payload: ChatRequest, _: None = Depends(require_auth)):
    healthy = sum(1 for t in target_state.values() if t.get("status") == "healthy")
    degraded = sum(1 for t in target_state.values() if t.get("status") == "degraded")
    warming_up = sum(1 for t in target_state.values() if t.get("status") == "warming_up")
    live_targets = [
        {
            "name": target["target"],
            "status": target["status"],
            "latency_ms": target["last_latency_ms"],
            "error_rate": target["last_error_rate"],
            "z_score": target["z_score"],
            "samples": target["samples"],
            "cooldown_remaining_s": recovery.cooldown_remaining(target["target"]),
        }
        for target in target_state.values()
    ]
    recent_incidents = [
        {
            "target": item["target"],
            "latency_ms": item["latency_ms"],
            "error_rate": item["error_rate"],
            "z_score": item["z_score"],
            "recovery_status": item["recovery"]["status"],
            "timestamp": item["timestamp"],
        }
        for item in list(incidents)[-10:]
    ]
    stats = {
        "total_targets": len(target_state),
        "healthy": healthy,
        "degraded": degraded,
        "warming_up": warming_up,
        "total_incidents": len(incidents),
        "cooldown_s": cooldown,
        "targets": live_targets,
        "recent_incidents": recent_incidents,
    }
    return await chat_with_assistant(payload.message, stats)
