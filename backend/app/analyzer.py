import logging
import os
import httpx

logger = logging.getLogger("netpulse.analyzer")


def _deterministic_analysis(
    target: str, latency_ms: float, error_rate: float, z_score: float
) -> str:
    if error_rate >= 0.2:
        return (
            f"Elevated failure rate ({error_rate * 100:.0f}%) on {target}. "
            "Run dry-run/webhook restart and re-verify TCP/HTTP health."
        )
    return (
        f"Latency anomaly (z={z_score}) on {target}. "
        "Inspect upstream transit, interface drops, and worker saturation."
    )


async def analyze_incident_with_source(
    target: str, latency_ms: float, error_rate: float, z_score: float
) -> tuple[str, str]:
    """Return (analysis_text, source) where source is 'groq' or 'rule_based_fallback'."""
    prompt = (
        f"Target '{target}' has latency={latency_ms}ms, "
        f"error_rate={error_rate * 100:.1f}%, z_score={z_score}. "
        "Provide 1 concise probable root cause and 1 immediate mitigation step."
    )

    groq_key = os.getenv("GROQ_API_KEY", "").strip()
    groq_url = os.getenv("GROQ_API_URL", "https://api.groq.com/openai/v1/chat/completions")
    if groq_key:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                resp = await client.post(
                    groq_url,
                    headers={"Authorization": f"Bearer {groq_key}"},
                    json={
                        "model": os.getenv("GROQ_MODEL", "openai/gpt-oss-20b"),
                        "messages": [{"role": "user", "content": prompt}],
                        "max_completion_tokens": 512,
                    },
                )
                if resp.status_code == 200:
                    data = resp.json()
                    choices = data.get("choices") or []
                    if choices and isinstance(choices[0], dict):
                        content = (choices[0].get("message") or {}).get("content", "").strip()
                        if content:
                            return content, "groq"
                    logger.warning("Groq response missing content; using fallback.")
                else:
                    logger.warning("Groq API returned HTTP %s; using fallback.", resp.status_code)
        except Exception as exc:
            logger.warning("Groq API error (%s); using fallback.", exc)

    return _deterministic_analysis(target, latency_ms, error_rate, z_score), "rule_based_fallback"


async def analyze_incident(
    target: str, latency_ms: float, error_rate: float, z_score: float
) -> str:
    """Backwards-compatible wrapper returning only the analysis text."""
    text, _ = await analyze_incident_with_source(target, latency_ms, error_rate, z_score)
    return text
