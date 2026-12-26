from datetime import date
from typing import Any

OPS = {"equals", "not_equals", "greater_than", "greater_than_or_equal", "less_than",
       "less_than_or_equal", "between", "in", "contains", "boolean"}


def get_value(profile: dict[str, Any], field: str) -> Any:
    current: Any = profile
    for part in field.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _number(value: Any) -> float | None:
    try:
        if isinstance(value, str):
            value = value.replace(",", "").strip()
        return float(value)
    except (TypeError, ValueError):
        return None


def evaluate(operator: str, actual: Any, expected: str) -> bool | None:
    op = operator.strip().lower()
    if op not in OPS:
        raise ValueError(f"unsupported eligibility operator: {operator}")
    if actual is None or actual == "":
        return None
    if op in {"greater_than", "greater_than_or_equal", "less_than", "less_than_or_equal"}:
        left, right = _number(actual), _number(expected)
        if left is None or right is None:
            return None
        return {"greater_than": left > right, "greater_than_or_equal": left >= right,
                "less_than": left < right, "less_than_or_equal": left <= right}[op]
    if op == "between":
        parts = [p.strip() for p in expected.split("|")]
        value = _number(actual)
        nums = [_number(p) for p in parts]
        return None if value is None or len(nums) != 2 or None in nums else nums[0] <= value <= nums[1]
    if op == "in":
        return str(actual).strip().casefold() in {p.strip().casefold() for p in expected.split("|")}
    if op == "contains":
        return expected.casefold() in str(actual).casefold()
    if op == "boolean":
        expected_bool = expected.casefold() in {"true", "1", "yes"}
        actual_bool = actual if isinstance(actual, bool) else str(actual).casefold() in {"true", "1", "yes"}
        return actual_bool is expected_bool
    if op in {"equals", "not_equals"}:
        same = str(actual).strip().casefold() == expected.strip().casefold()
        return same if op == "equals" else not same
    return None


def assess(scheme_id: str, profile: dict[str, Any], rules: list[dict[str, str]]) -> dict[str, Any]:
    relevant = [r for r in rules if r.get("scheme_id", "").casefold() == scheme_id.casefold()]
    checks, unknown, failed = [], [], []
    today = date.today().isoformat()
    for rule in relevant:
        if rule.get("effective_from") and rule["effective_from"] > today:
            continue
        if rule.get("effective_to") and rule["effective_to"] < today:
            continue
        field = rule.get("field_name", "")
        actual = get_value(profile, field)
        try:
            result = evaluate(rule.get("operator", ""), actual, rule.get("expected_value", ""))
        except ValueError as exc:
            result = None
            error = str(exc)
        else:
            error = None
        state = "unknown" if result is None else "pass" if result else "fail"
        required = str(rule.get("is_required", "true")).strip().lower() in {"true", "1", "yes"}
        if state == "unknown":
            if required:
                unknown.append(field)
        elif state == "fail":
            failed.append(field)
        checks.append({"field": field, "result": state, "expected": rule.get("expected_value"),
                       "provided": actual, "operator": rule.get("operator"),
                       "is_required": required, "explanation": rule.get("rule_description", ""), "source_url": rule.get("source_url", ""),
                       **({"error": error} if error else {})})
    if failed:
        status = "does_not_appear_to_meet"
        reason = "At least one provided profile detail does not meet a stated condition."
    elif unknown:
        status = "more_information_required"
        reason = "Some conditions cannot be assessed because profile information is missing or unsupported."
    elif checks:
        status = "potentially_eligible"
        reason = "All available structured conditions passed; the administering department makes the final decision."
    else:
        status = "more_information_required"
        reason = "No current structured eligibility rules are available for this scheme."
    return {"scheme_id": scheme_id, "assessment": status, "conditions": checks,
            "missing_information": sorted(set(unknown)), "reason": reason,
            "official_decision_required": True}
