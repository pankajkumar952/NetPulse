import argparse
import os
import random
import time
import httpx
from dotenv import load_dotenv

load_dotenv()

DEFAULT_API_URL = os.getenv("NETPULSE_API_URL", "http://127.0.0.1:8000/api/ingest")
TARGETS = ["core-router-01", "edge-gateway-hyd", "auth-service"]


def run(api_url: str = DEFAULT_API_URL, iterations: int = 20, delay_s: float = 1.0) -> int:
    failures = 0
    with httpx.Client(timeout=5.0) as client:
        headers = {}
        if os.getenv("AUTH_ENABLED", "true").strip().lower() in ("1", "true", "yes"):
            auth_url = os.getenv(
                "NETPULSE_AUTH_URL",
                f"{api_url.rsplit('/api/', 1)[0]}/api/auth/login",
            )
            login = client.post(
                auth_url,
                json={
                    "username": os.getenv("AUTH_USERNAME", "admin"),
                    "password": os.getenv("AUTH_PASSWORD", ""),
                },
            )
            if login.status_code != 200:
                print(f"AUTH login failed: HTTP {login.status_code}")
                return 1
            headers["Authorization"] = f"Bearer {login.json()['access_token']}"
        for i in range(1, iterations + 1):
            target = random.choice(TARGETS)
            if i % 6 == 0:
                latency_ms = round(random.uniform(190.0, 340.0), 2)
                error_rate = 0.35
                kind = "SPIKE"
            else:
                latency_ms = round(random.uniform(18.0, 34.0), 2)
                error_rate = 0.0
                kind = "NORMAL"

            payload = {
                "target": target,
                "latency_ms": latency_ms,
                "error_rate": error_rate,
                "dry_run": True,
            }
            try:
                resp = client.post(api_url, json=payload, headers=headers)
                if resp.status_code >= 400:
                    failures += 1
                print(
                    f"[{i:02d}] {kind:6s} | {target:18s} | {latency_ms:6.2f}ms "
                    f"| err={error_rate:.2f} | -> HTTP {resp.status_code}"
                )
            except httpx.HTTPError as exc:
                failures += 1
                print(f"[{i:02d}] ERROR  | {target:18s} | {exc}")

            if delay_s > 0 and i < iterations:
                time.sleep(delay_s)
    return failures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="NetPulse AI synthetic telemetry simulator")
    parser.add_argument("--url", default=DEFAULT_API_URL)
    parser.add_argument("--iterations", type=int, default=20)
    parser.add_argument("--delay", type=float, default=1.0)
    args = parser.parse_args()
    try:
        raise SystemExit(1 if run(args.url, args.iterations, args.delay) else 0)
    except KeyboardInterrupt:
        print("\nSimulator stopped.")
