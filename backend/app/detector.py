import math
from statistics import mean, pstdev
from typing import Iterable


def detect_latency_anomaly(
    samples: Iterable[float], current: float, threshold: float = 2.5
) -> dict:
    """Detect latency anomalies using rolling Z-score with a 5-sample warm-up.

    Uses a minimum effective std floor (5% of baseline mean or 1.0 ms) so a
    perfectly flat baseline doesn't produce false-positive z-scores on tiny jitter.
    """
    if not math.isfinite(current) or current < 0:
        raise ValueError("current latency_ms must be a finite non-negative number")
    if threshold <= 0 or not math.isfinite(threshold):
        raise ValueError("threshold must be a positive finite number")

    history = [float(x) for x in samples if math.isfinite(x) and x >= 0]
    if len(history) < 5:
        return {
            "is_anomaly": False,
            "z_score": 0.0,
            "reason": "warming_up",
            "current_ms": round(current, 2),
        }

    avg = mean(history)
    raw_std = pstdev(history)
    effective_std = max(raw_std, avg * 0.05, 1.0)
    z_score = (current - avg) / effective_std

    return {
        "is_anomaly": z_score >= threshold,
        "z_score": round(z_score, 2),
        "baseline_ms": round(avg, 2),
        "current_ms": round(current, 2),
    }
