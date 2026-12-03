import statistics
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class DetectedAnomaly:
    timestamp: datetime
    actual_value: float
    expected_range: dict[str, float] | None
    method: str
    severity: str
    score: float | None = None
    confidence: float | None = None


def detect_threshold(
    points: list[tuple[datetime, float]],
    lower_bound: float | None = None,
    upper_bound: float | None = None,
    severity: str = "HIGH",
) -> list[DetectedAnomaly]:
    """Deterministic static threshold anomaly detection."""
    if lower_bound is None and upper_bound is None:
        raise ValueError("At least one of lower_bound or upper_bound must be provided.")

    expected: dict[str, float] = {}
    if lower_bound is not None:
        expected["minimum"] = float(lower_bound)
    if upper_bound is not None:
        expected["maximum"] = float(upper_bound)

    found: list[DetectedAnomaly] = []
    for ts, val in sorted(points, key=lambda p: p[0]):
        violated = (lower_bound is not None and val < lower_bound) or (
            upper_bound is not None and val > upper_bound
        )
        if violated:
            found.append(
                DetectedAnomaly(
                    timestamp=ts,
                    actual_value=round(float(val), 4),
                    expected_range=expected,
                    method="threshold",
                    severity=severity,
                    score=None,
                    confidence=None,
                )
            )
    return found


def detect_moving_average(
    points: list[tuple[datetime, float]],
    window_size: int = 5,
    deviation_threshold: float = 2.0,
) -> list[DetectedAnomaly]:
    """Rolling window moving average & stddev anomaly detection."""
    ordered = sorted(points, key=lambda p: p[0])
    if len(ordered) <= window_size:
        return []

    found: list[DetectedAnomaly] = []
    for idx in range(window_size, len(ordered)):
        window_vals = [float(v) for _, v in ordered[idx - window_size : idx]]
        ma = statistics.fmean(window_vals)
        std = statistics.stdev(window_vals) if len(window_vals) >= 2 else 0.0
        ts, val = ordered[idx]
        if std > 0 and abs(val - ma) > deviation_threshold * std:
            z = abs(val - ma) / std
            sev = "CRITICAL" if z >= deviation_threshold * 1.5 else "MEDIUM"
            found.append(
                DetectedAnomaly(
                    timestamp=ts,
                    actual_value=round(float(val), 4),
                    expected_range={
                        "minimum": round(ma - deviation_threshold * std, 4),
                        "maximum": round(ma + deviation_threshold * std, 4),
                    },
                    method="moving_average",
                    severity=sev,
                    score=round(z, 4),
                    confidence=None,
                )
            )
    return found


def detect_zscore(
    points: list[tuple[datetime, float]],
    zscore_threshold: float = 3.0,
) -> list[DetectedAnomaly]:
    """Statistical Z-score outlier detection."""
    if not (1.0 <= zscore_threshold <= 10.0):
        raise ValueError("zscore_threshold must be between 1.0 and 10.0.")
    ordered = sorted(points, key=lambda p: p[0])
    if len(ordered) < 3:
        return []

    vals = [float(v) for _, v in ordered]
    mean = statistics.fmean(vals)
    std = statistics.stdev(vals)
    if std <= 0:
        return []

    found: list[DetectedAnomaly] = []
    for ts, val in ordered:
        z = (val - mean) / std
        if abs(z) >= zscore_threshold:
            sev = "CRITICAL" if abs(z) >= zscore_threshold + 1.5 else "HIGH"
            found.append(
                DetectedAnomaly(
                    timestamp=ts,
                    actual_value=round(float(val), 4),
                    expected_range={
                        "minimum": round(mean - zscore_threshold * std, 4),
                        "maximum": round(mean + zscore_threshold * std, 4),
                    },
                    method="zscore",
                    severity=sev,
                    score=round(z, 4),
                    confidence=None,
                )
            )
    return found


def detect_iqr(
    points: list[tuple[datetime, float]],
    multiplier: float = 1.5,
) -> tuple[float, float, list[DetectedAnomaly]]:
    """Interquartile Range (IQR) statistical outlier detection."""
    if not (0.5 <= multiplier <= 5.0):
        raise ValueError("IQR multiplier must be between 0.5 and 5.0.")
    ordered = sorted(points, key=lambda p: p[0])
    if len(ordered) < 4:
        return 0.0, 0.0, []

    vals = sorted(float(v) for _, v in ordered)
    quartiles = statistics.quantiles(vals, n=4)
    q1, q3 = quartiles[0], quartiles[2]
    iqr = q3 - q1
    lower_fence = round(q1 - multiplier * iqr, 4)
    upper_fence = round(q3 + multiplier * iqr, 4)

    found: list[DetectedAnomaly] = []
    for ts, val in ordered:
        if val < lower_fence or val > upper_fence:
            found.append(
                DetectedAnomaly(
                    timestamp=ts,
                    actual_value=round(float(val), 4),
                    expected_range={"minimum": lower_fence, "maximum": upper_fence},
                    method="iqr",
                    severity="HIGH",
                    score=None,
                    confidence=None,
                )
            )
    return lower_fence, upper_fence, found
