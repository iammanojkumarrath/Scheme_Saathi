from app.services.eligibility import assess, evaluate
from app.scripts.import_csv import validate
from pathlib import Path


def test_eligibility_missing_is_unknown():
    rules = [{"scheme_id": "S1", "field_name": "age", "operator": "between", "expected_value": "18|30",
              "is_required": "true", "rule_description": "Age range"}]
    result = assess("S1", {}, rules)
    assert result["assessment"] == "more_information_required"
    assert result["conditions"][0]["result"] == "unknown"


def test_eligibility_pass_and_fail():
    assert evaluate("greater_than_or_equal", 18, "18") is True
    assert evaluate("equals", "Odisha", "Delhi") is False


def test_invalid_operator_is_rejected():
    try:
        evaluate("approx", 1, "1")
    except ValueError:
        pass
    else:
        raise AssertionError("invalid operators must fail closed")


def test_empty_dataset_import_validation():
    report = validate(Path("data").resolve())
    assert report["files"]["schemes.csv"]["records"] == 0
    assert report["files"]["portal_sources.csv"]["records"] == 21
    assert report["files"]["schemes.csv"]["status"] == "valid"
