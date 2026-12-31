import asyncio
import math
import time
import httpx


class RecoveryEngine:
    """Cooldown-guarded automated recovery executor supporting dry-run and webhooks.

    Thread/coroutine safe via an internal asyncio.Lock so simultaneous spikes
    for the same target cannot bypass the cooldown window.
    """

    def __init__(self, cooldown_seconds: int = 60):
        if cooldown_seconds < 0:
            raise ValueError("cooldown_seconds must be non-negative")
        self.cooldown_seconds = cooldown_seconds
        self._last_action_at: dict[str, float] = {}
        self._lock = asyncio.Lock()

    def reset_target(self, target: str) -> bool:
        """Clear cooldown state for a specific target. Returns True if cleared."""
        return self._last_action_at.pop(target, None) is not None

    def cooldown_remaining(self, target: str) -> int:
        last = self._last_action_at.get(target)
        if last is None:
            return 0
        elapsed = time.monotonic() - last
        if elapsed >= self.cooldown_seconds:
            return 0
        return max(1, math.ceil(self.cooldown_seconds - elapsed))

    async def trigger(
        self, target: str, webhook_url: str | None = None, dry_run: bool = True
    ) -> dict:
        async with self._lock:
            remaining = self.cooldown_remaining(target)
            if remaining > 0:
                return {
                    "status": "skipped",
                    "reason": f"cooldown_active ({remaining}s left)",
                    "cooldown_remaining_s": remaining,
                    "target": target,
                }
            # Reserve cooldown slot atomically before network I/O
            self._last_action_at[target] = time.monotonic()

        if dry_run or not webhook_url:
            return {
                "status": "simulated",
                "action": "restart_and_verify",
                "target": target,
            }

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(
                    webhook_url, json={"target": target, "action": "recover"}
                )
                if 200 <= resp.status_code < 300:
                    return {
                        "status": "executed",
                        "http_status": resp.status_code,
                        "target": target,
                    }
                return {
                    "status": "failed",
                    "http_status": resp.status_code,
                    "error": f"webhook returned HTTP {resp.status_code}",
                    "target": target,
                }
        except Exception as exc:
            return {"status": "failed", "error": str(exc), "target": target}
