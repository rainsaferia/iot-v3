from dataclasses import dataclass, field
from typing import Any

from pydantic import ValidationError

from app.modules.dashboards.schemas import ZorivaDashboardConfig


@dataclass
class DashboardValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    parsed: ZorivaDashboardConfig | None = None


def validate_dashboard_config(
    raw_config: dict[str, Any],
    allowed_devices: dict[str, set[str]] | None = None,
) -> DashboardValidationResult:
    """Validate raw dashboard JSON against schema v1.0, anti-JS rules, and workspace devices."""
    try:
        parsed = ZorivaDashboardConfig.model_validate(raw_config)
    except ValidationError as exc:
        errors = [
            f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}" for err in exc.errors()
        ]
        return DashboardValidationResult(valid=False, errors=errors)

    errors: list[str] = []
    warnings: list[str] = []

    if allowed_devices is not None:
        for w in parsed.widgets:
            for dev_code in w.data_binding.device_ids:
                if dev_code not in allowed_devices:
                    errors.append(
                        f"Widget '{w.widget_key}': device '{dev_code}' is not available in workspace"
                    )
                    continue
                dev_metrics = allowed_devices[dev_code]
                for metric in w.data_binding.metrics:
                    if dev_metrics and metric not in dev_metrics:
                        errors.append(
                            f"Widget '{w.widget_key}': metric '{metric}' not found on device '{dev_code}'"
                        )

    if not parsed.widgets:
        warnings.append("Dashboard has no widgets configured yet.")

    return DashboardValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        parsed=parsed if len(errors) == 0 else None,
    )
