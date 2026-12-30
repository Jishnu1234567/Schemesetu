"""Eligibility assessment engine (FR3).

Compares citizen-provided profile values with the structured criteria defined for
each published scheme. The result is an assessment only; it never replaces the
official decision of the concerned department (SRS 3.2.5).
"""
from decimal import Decimal, InvalidOperation

from accounts.models import CitizenProfile

ELIGIBILITY_FIELDS = {
    "age": {"label": "Age (years)", "type": "number"},
    "annual_income": {"label": "Annual household income (INR)", "type": "number"},
    "gender": {"label": "Gender", "type": "choice"},
    "category": {"label": "Category", "type": "choice"},
    "occupation": {"label": "Occupation", "type": "text"},
    "district": {"label": "District of residence", "type": "choice"},
}

FIELD_CHOICES = [(key, cfg["label"]) for key, cfg in ELIGIBILITY_FIELDS.items()]

OPERATOR_CHOICES = [
    ("lte", "Less than or equal to (<=)"),
    ("lt", "Less than (<)"),
    ("gte", "Greater than or equal to (>=)"),
    ("gt", "Greater than (>)"),
    ("eq", "Equals (=)"),
    ("neq", "Not equal to (!=)"),
    ("in", "Is one of (comma-separated values)"),
]

NUMERIC_OPERATORS = {"lte", "lt", "gte", "gt"}
SYMBOLS = {"lte": "<=", "lt": "<", "gte": ">=", "gt": ">", "eq": "=", "neq": "!=", "in": "in"}

RESULT_LABELS = {
    "MATCHED": "May be eligible",
    "NEEDS_INFO": "Needs more information",
    "NOT_MATCHED": "Does not match",
}
RESULT_ORDER = {"MATCHED": 0, "NEEDS_INFO": 1, "NOT_MATCHED": 2}


def _to_decimal(value):
    try:
        return Decimal(str(value).strip())
    except (InvalidOperation, ValueError, TypeError):
        return None


def _compare_numbers(left, operator, right):
    return {
        "lte": left <= right,
        "lt": left < right,
        "gte": left >= right,
        "gt": left > right,
    }[operator]


def evaluate_criterion(field, operator, target_value, citizen_value):
    """Return (state, human-readable message) where state is PASS, FAIL or MISSING."""
    cfg = ELIGIBILITY_FIELDS.get(field, {"label": field, "type": "text"})
    label = cfg["label"]
    symbol = SYMBOLS.get(operator, operator)
    target_display = str(target_value)
    citizen_display = "not provided" if citizen_value in (None, "") else str(citizen_value)

    if citizen_value in (None, ""):
        return "MISSING", f"{label} is not filled in your profile (required: {symbol} {target_display})."

    if operator in NUMERIC_OPERATORS:
        left = _to_decimal(citizen_value)
        right = _to_decimal(target_value)
        if left is None:
            return "MISSING", f"{label} in your profile is not a valid number."
        if right is None:
            return "FAIL", f"Criterion '{label} {symbol} {target_display}' is not a valid number."
        passed = _compare_numbers(left, operator, right)
        result = "PASS" if passed else "FAIL"
        return result, f"{symbol} {target_display} (your value: {citizen_display})"

    if operator == "in":
        choices = [part.strip() for part in target_display.split(",") if part.strip()]
        if cfg["type"] == "number":
            left = _to_decimal(citizen_value)
            options = [_to_decimal(c) for c in choices]
            passed = left is not None and left in options
        else:
            passed = str(citizen_value).strip().casefold() in {c.casefold() for c in choices}
    elif operator in ("eq", "neq"):
        if cfg["type"] == "number":
            left, right = _to_decimal(citizen_value), _to_decimal(target_value)
            equal = left is not None and right is not None and left == right
        else:
            equal = str(citizen_value).strip().casefold() == target_display.strip().casefold()
        passed = equal if operator == "eq" else not equal
    else:
        return "FAIL", f"Unsupported operator '{operator}' for {label}."

    result = "PASS" if passed else "FAIL"
    return result, f"{symbol} {target_display} (your value: {citizen_display})"


def assess_scheme(scheme, profile):
    """Assess one scheme for a citizen profile; returns a result dict."""
    if profile is None:
        return {
            "status": "NEEDS_INFO",
            "label": RESULT_LABELS["NEEDS_INFO"],
            "details": ["Please complete your citizen profile to check eligibility."],
        }

    values = profile.eligibility_values()
    criteria = list(scheme.criteria.all())
    if not criteria:
        return {
            "status": "MATCHED",
            "label": RESULT_LABELS["MATCHED"],
            "details": ["No specific eligibility criteria are defined for this scheme."],
        }

    details = []
    states = []
    for criterion in criteria:
        state, message = evaluate_criterion(
            criterion.field, criterion.operator, criterion.value,
            values.get(criterion.field),
        )
        states.append(state)
        cfg = ELIGIBILITY_FIELDS.get(criterion.field, {"label": criterion.field})
        prefix = {"PASS": "Met", "FAIL": "Not met", "MISSING": "Missing"}[state]
        details.append({
            "state": state,
            "text": f"{prefix} - {cfg['label']}: {message}",
            "note": criterion.description,
        })

    if "FAIL" in states:
        status = "NOT_MATCHED"
    elif "MISSING" in states:
        status = "NEEDS_INFO"
    else:
        status = "MATCHED"

    return {"status": status, "label": RESULT_LABELS[status], "details": details}


def assess_published_schemes(profile):
    """Assess every published scheme and return results sorted best-match first."""
    from schemes.models import Scheme

    results = []
    for scheme in Scheme.objects.published().prefetch_related("criteria"):
        result = assess_scheme(scheme, profile)
        results.append({"scheme": scheme, "result": result})
    results.sort(key=lambda item: RESULT_ORDER[item["result"]["status"]])
    return results


def get_or_create_profile(user):
    profile, _ = CitizenProfile.objects.get_or_create(user=user)
    return profile
