import statistics
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class StatisticsResult:
    mean: float
    min: float
    max: float
    stddev: float
    median: float
    sample_count: int
    missing_count: int
    completeness_percent: float
    unit: str | None = None


@dataclass(frozen=True)
class PeriodComparisonResult:
    period_a_value: float
    period_b_value: float
    absolute_change: float
    percentage_change: float | None
    unit: str | None = None


@dataclass(frozen=True)
class TrendResult:
    direction: str
    slope: float
    r_squared: float
    sample_count: int
    unit: str | None = None


def compute_descriptive_statistics(
    values: list[float],
    expected_samples: int | None = None,
    unit: str | None = None,
) -> StatisticsResult:
    """Compute descriptive statistics deterministically; missing values are never treated as zero."""
    if not values:
        raise ValueError("NO_DATA")

    n = len(values)
    mean_val = statistics.fmean(values)
    stddev_val = statistics.stdev(values) if n >= 2 else 0.0
    median_val = statistics.median(values)

    if expected_samples is not None and expected_samples > 0:
        missing = max(0, expected_samples - n)
        completeness = round(min(100.0, (n / expected_samples) * 100.0), 2)
    else:
        missing = 0
        completeness = 100.0

    return StatisticsResult(
        mean=round(mean_val, 4),
        min=round(min(values), 4),
        max=round(max(values), 4),
        stddev=round(stddev_val, 4),
        median=round(median_val, 4),
        sample_count=n,
        missing_count=missing,
        completeness_percent=completeness,
        unit=unit,
    )


def _aggregate_values(values: list[float], aggregation: str) -> float:
    if not values:
        raise ValueError("NO_DATA")
    if aggregation == "avg":
        return statistics.fmean(values)
    if aggregation == "sum":
        return sum(values)
    if aggregation == "min":
        return min(values)
    if aggregation == "max":
        return max(values)
    if aggregation == "count":
        return float(len(values))
    raise ValueError(f"Unsupported aggregation: {aggregation}")


def compute_period_comparison(
    values_a: list[float],
    values_b: list[float],
    aggregation: str = "avg",
    unit: str | None = None,
) -> PeriodComparisonResult:
    """Compare two periods deterministically; returns percentage_change=None if period_a == 0."""
    val_a = _aggregate_values(values_a, aggregation)
    val_b = _aggregate_values(values_b, aggregation)
    abs_change = val_b - val_a
    pct_change = round((abs_change / val_a) * 100.0, 2) if val_a != 0 else None
    return PeriodComparisonResult(
        period_a_value=round(val_a, 4),
        period_b_value=round(val_b, 4),
        absolute_change=round(abs_change, 4),
        percentage_change=pct_change,
        unit=unit,
    )


def compute_linear_trend(
    points: list[tuple[datetime, float]],
    unit: str | None = None,
) -> TrendResult:
    """Compute OLS linear regression slope (unit/day) and R^2 over timestamped points."""
    if len(points) < 2:
        raise ValueError("INSUFFICIENT_DATA")

    ordered = sorted(points, key=lambda p: p[0])
    t0 = ordered[0][0]
    xs = [(ts - t0).total_seconds() / 86400.0 for ts, _ in ordered]
    ys = [float(v) for _, v in ordered]

    x_mean = statistics.fmean(xs)
    y_mean = statistics.fmean(ys)
    ss_xx = sum((x - x_mean) ** 2 for x in xs)
    ss_yy = sum((y - y_mean) ** 2 for y in ys)
    ss_xy = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys, strict=True))

    if ss_xx == 0:
        raise ValueError("ZERO_TIME_SPAN")

    slope = ss_xy / ss_xx
    r_squared = (ss_xy ** 2) / (ss_xx * ss_yy) if ss_yy > 0 else 1.0

    eps = 1e-6
    if slope > eps:
        direction = "INCREASING"
    elif slope < -eps:
        direction = "DECREASING"
    else:
        direction = "STABLE"

    return TrendResult(
        direction=direction,
        slope=round(slope, 4),
        r_squared=round(min(1.0, max(0.0, r_squared)), 4),
        sample_count=len(ordered),
        unit=f"{unit}/day" if unit else None,
    )


def build_echarts_series(
    name: str,
    unit: str | None,
    points: list[tuple[datetime, float]],
    chart_type: str = "line",
) -> dict:
    """Format timestamped values into Apache ECharts compatible series dictionary."""
    ordered = sorted(points, key=lambda p: p[0])
    return {
        "chart_type": chart_type,
        "x_key": "timestamp",
        "series": [
            {
                "name": name,
                "unit": unit,
                "data": [[ts.isoformat(), val] for ts, val in ordered],
            }
        ],
    }
