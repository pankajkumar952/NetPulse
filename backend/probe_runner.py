import argparse
import os
import socket
import time
import httpx
from dotenv import load_dotenv

load_dotenv()

DEFAULT_API_URL = os.getenv("NETPULSE_API_URL", "http://127.0.0.1:8000/api/ingest")
PROBES = [
    ("dns-cloudflare", "1.1.1.1", 443),
    ("dns-google", "8.8.8.8", 443),
]


def tcp_probe(host: str, port: int, timeout: float = 2.0) -> tuple[float, float]:
    start = time.perf_counter()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            elapsed_ms = (time.perf_counter() - start) * 1000.0
            return round(elapsed_ms, 2), 0.0
    except OSError:
        return 2000.0, 1.0


def run_once(api_url: str = DEFAULT_API_URL) -> int:
    failures = 0
    with httpx.Client(timeout=5.0) as client:
        headers = {}
        if os.getenv("AUTH_ENABLED", "true").strip().lower() in ("1", "true", "yes"):
            auth_url = os.getenv(
                "NETPULSE_AUTH_URL",
                f"{api_url.rsplit('/api/', 1)[0]}/api/auth/login",
            )
            try:
                login = client.post(
                    auth_url,
                    json={
                        "username": os.getenv("AUTH_USERNAME", "admin"),
                        "password": os.getenv("AUTH_PASSWORD", ""),
                    },
                )
                login.raise_for_status()
                headers["Authorization"] = f"Bearer {login.json()['access_token']}"
            except httpx.HTTPError as exc:
                print(f"AUTH login failed: {exc}")
                return 1
        for name, host, port in PROBES:
            latency_ms, error_rate = tcp_probe(host, port)
            payload = {
                "target": name,
                "latency_ms": latency_ms,
                "error_rate": error_rate,
                "dry_run": True,
            }
            try:
                resp = client.post(api_url, json=payload, headers=headers)
                if resp.status_code >= 400:
                    failures += 1
                print(
                    f"PROBE {name:16s} ({host}:{port}) -> {latency_ms:7.2f}ms "
                    f"| err={error_rate:.1f} | HTTP {resp.status_code}"
                )
            except httpx.HTTPError as exc:
                failures += 1
                print(f"PROBE {name:16s} ({host}:{port}) -> ingest error: {exc}")
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="NetPulse AI TCP reachability probe runner")
    parser.add_argument("--url", default=DEFAULT_API_URL)
    parser.add_argument("--interval", type=float, default=5.0)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    try:
        if args.once:
            raise SystemExit(1 if run_once(args.url) else 0)
        while True:
            run_once(args.url)
            time.sleep(args.interval)
    except KeyboardInterrupt:
        print("\nProbe runner stopped.")
