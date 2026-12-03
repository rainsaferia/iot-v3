from dataclasses import dataclass, field
from typing import Any

ALLOWED_MVP_TRIGGERS = frozenset(
    {"TELEMETRY_THRESHOLD", "DEVICE_OFFLINE", "ANOMALY_DETECTED", "SCHEDULED", "MANUAL"}
)
ALLOWED_MVP_ACTIONS = frozenset(
    {"IN_APP_NOTIFICATION", "EMAIL_NOTIFICATION", "CREATE_EVENT", "GENERATE_REPORT"}
)
PROHIBITED_ACTIONS = frozenset(
    {"DEVICE_COMMAND", "PLC_CONTROL", "ACTUATOR", "FIRMWARE_UPDATE", "SHELL_EXEC", "ARBITRARY_WEBHOOK"}
)
ALLOWED_OPERATORS = frozenset(
    {"GREATER_THAN", "LESS_THAN", "EQUALS", "GREATER_OR_EQUAL", "LESS_OR_EQUAL"}
)


@dataclass
class WorkflowValidationResult:
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def validate_workflow_config(config: dict[str, Any]) -> WorkflowValidationResult:
    """Validate workflow trigger, conditions, and actions with strict anti-PLC guard (AGENT-006 §9)."""
    errors: list[str] = []
    warnings: list[str] = []

    trigger = config.get("trigger") or {}
    trigger_type = str(trigger.get("type", "")).upper()
    if trigger_type not in ALLOWED_MVP_TRIGGERS:
        errors.append(f"Unsupported or missing trigger type '{trigger_type}'.")

    conditions = config.get("conditions") or []
    if trigger_type == "TELEMETRY_THRESHOLD":
        if not conditions:
            errors.append("TELEMETRY_THRESHOLD workflow requires at least one condition.")
        for cond in conditions:
            op = str(cond.get("operator", "")).upper()
            if op not in ALLOWED_OPERATORS:
                errors.append(f"Unsupported condition operator '{op}'.")
            if not isinstance(cond.get("value"), (int, float)) or isinstance(cond.get("value"), bool):
                errors.append("Threshold condition 'value' must be numeric.")

    actions = config.get("actions") or []
    if not actions:
        errors.append("Workflow must define at least one action.")

    src_wf_id = trigger.get("workflow_id")
    for idx, act in enumerate(actions):
        act_type = str(act.get("type", "")).upper()
        if act_type in PROHIBITED_ACTIONS:
            errors.append(
                f"Action[{idx}] '{act_type}' is PROHIBITED: physical PLC/device control is forbidden."
            )
        elif act_type not in ALLOWED_MVP_ACTIONS:
            errors.append(f"Action[{idx}] '{act_type}' is not in the MVP action registry.")

        if src_wf_id and act.get("target_workflow_id") == src_wf_id:
            errors.append("Circular workflow reference detected.")

    return WorkflowValidationResult(valid=len(errors) == 0, errors=errors, warnings=warnings)
