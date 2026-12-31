import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_ROOT / "backend"


def check(label: str, ok: bool, detail: str) -> bool:
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {label}: {detail}")
    return ok


def check_optional(label: str, configured: bool, detail: str) -> None:
    status = "PASS" if configured else "OPTIONAL"
    print(f"[{status}] {label}: {detail}")


def check_groq_api_key(api_key: str, endpoint: str) -> tuple[bool, str]:
    endpoint = endpoint.rstrip("/")
    if endpoint.endswith("/chat/completions"):
        models_url = endpoint[: -len("/chat/completions")] + "/models"
    else:
        models_url = endpoint + "/models"

    try:
        response = httpx.get(
            models_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=5.0,
        )
    except httpx.HTTPError as exc:
        return False, f"Could not reach Groq API ({exc.__class__.__name__})"

    if 200 <= response.status_code < 300:
        return True, "API key accepted"
    if response.status_code in (401, 403):
        return False, f"API key rejected (HTTP {response.status_code})"
    return False, f"Groq API check returned HTTP {response.status_code}"


def main() -> int:
    load_dotenv(PROJECT_ROOT / ".env")

    all_ok = True
    all_ok &= check("Python", sys.version_info >= (3, 11), f"{sys.version_info.major}.{sys.version_info.minor}")
    all_ok &= check(".env file", (PROJECT_ROOT / ".env").is_file(), str(PROJECT_ROOT / ".env"))
    all_ok &= check("Backend package", (BACKEND_DIR / "app" / "main.py").is_file(), "app.main available")
    all_ok &= check("Frontend", (PROJECT_ROOT / "frontend" / "index.html").is_file(), "dashboard available")
    all_ok &= check("Virtual environment", (BACKEND_DIR / ".venv").is_dir(), str(BACKEND_DIR / ".venv"))

    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    supabase_url = os.getenv("SUPABASE_URL", "").strip()
    supabase_key = os.getenv("SUPABASE_SERVICE_KEY", "").strip()

    if groq_key:
        groq_ok, groq_detail = check_groq_api_key(
            groq_key,
            os.getenv("GROQ_API_URL", "https://api.groq.com/openai/v1/chat/completions"),
        )
        all_ok &= check("Groq API key", groq_ok, groq_detail)
    else:
        check_optional("Groq AI", False, "not configured; rule-based fallback active")
    check_optional(
        "Supabase persistence",
        bool(supabase_url and supabase_key),
        "configured" if supabase_url and supabase_key else "optional; in-memory storage active",
    )
    auth_enabled = os.getenv("AUTH_ENABLED", "true").strip().lower() in ("1", "true", "yes")
    auth_password = os.getenv("AUTH_PASSWORD", "").strip()
    usable_password = bool(auth_password) and auth_password.lower() not in {
        "netpulse",
        "change-this-password",
    }
    check(
        "Dashboard authentication",
        not auth_enabled or usable_password,
        "enabled with configured password" if auth_enabled and usable_password else
        ("disabled" if not auth_enabled else "password missing or placeholder"),
    )
    registration_enabled = os.getenv("ALLOW_REGISTRATION", "false").strip().lower() in ("1", "true", "yes")
    check_optional(
        "Public registration",
        not registration_enabled,
        "disabled" if not registration_enabled else "enabled by configuration",
    )
    autoprobe_enabled = os.getenv("AUTOPROBE_ENABLED", "true").strip().lower() in ("1", "true", "yes")
    check(
        "Automatic probes",
        autoprobe_enabled,
        "enabled" if autoprobe_enabled else "disabled",
    )

    api_url = os.getenv("NETPULSE_API_URL", "http://127.0.0.1:8000")
    try:
        response = httpx.get(f"{api_url.rstrip('/')}/health", timeout=3.0)
        all_ok &= check("Backend API", response.status_code == 200, f"{api_url} returned HTTP {response.status_code}")
    except httpx.HTTPError as exc:
        all_ok &= check("Backend API", False, f"{api_url} is not reachable ({exc.__class__.__name__})")

    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
