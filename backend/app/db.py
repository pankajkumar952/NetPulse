import logging
import os
import httpx

logger = logging.getLogger("netpulse.db")


async def fetch_recent_incidents(limit: int = 100) -> dict:
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_SERVICE_KEY", "").strip()
    if not url or not key:
        return {"configured": False, "incidents": [], "reason": "not_configured"}

    endpoint = f"{url.rstrip('/')}/rest/v1/incidents"
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Accept": "application/json",
    }
    params = {
        "select": "target,latency_ms,error_rate,z_score,analysis,recovery_status,created_at",
        "order": "created_at.desc",
        "limit": str(max(1, min(limit, 200))),
    }
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.get(endpoint, headers=headers, params=params)
            if not 200 <= resp.status_code < 300:
                logger.warning("Supabase read failed with HTTP %s", resp.status_code)
                return {"configured": True, "incidents": [], "reason": "http_error", "http_status": resp.status_code}
            rows = resp.json()
            incidents = [
                {
                    "timestamp": row.get("created_at"),
                    "target": row.get("target"),
                    "latency_ms": row.get("latency_ms"),
                    "error_rate": row.get("error_rate"),
                    "z_score": row.get("z_score"),
                    "analysis": row.get("analysis"),
                    "analysis_source": "persisted",
                    "recovery": {"status": row.get("recovery_status", "unknown")},
                    "db": {"persisted": True},
                }
                for row in rows
            ]
            return {"configured": True, "incidents": incidents, "reason": "ok"}
    except Exception as exc:
        logger.warning("Supabase read error: %s", exc)
        return {"configured": True, "incidents": [], "reason": str(exc)}


async def persist_incident(record: dict) -> dict:
    """Persist incident record to Supabase REST API if configured.

    Returns a structured status dict rather than silently swallowing errors.
    """
    url = os.getenv("SUPABASE_URL", "").strip()
    key = os.getenv("SUPABASE_SERVICE_KEY", "").strip()
    if not url or not key:
        return {"persisted": False, "reason": "not_configured"}

    endpoint = f"{url.rstrip('/')}/rest/v1/incidents"
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Prefer": "return=minimal",
    }
    payload = {
        "target": record["target"],
        "latency_ms": record["latency_ms"],
        "error_rate": record["error_rate"],
        "z_score": record["z_score"],
        "analysis": record["analysis"],
        "recovery_status": record["recovery"]["status"],
    }
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
            if 200 <= resp.status_code < 300:
                return {"persisted": True, "http_status": resp.status_code}
            logger.warning("Supabase insert failed with HTTP %s", resp.status_code)
            return {
                "persisted": False,
                "reason": "http_error",
                "http_status": resp.status_code,
            }
    except Exception as exc:
        logger.warning("Supabase insert error: %s", exc)
        return {"persisted": False, "reason": str(exc)}
