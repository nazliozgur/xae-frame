"""Threshold checks report a number against a threshold. They must never claim compliance."""
import json

import numpy as np
import pytest

from src.compliance.governance import BELOW, MET, NO_EVIDENCE, ThresholdChecks

CHECKS = [("check_data_quality", 80), ("check_fairness", 0.80), ("check_explanation_fidelity", 0.90)]


@pytest.mark.parametrize("name, threshold", CHECKS)
def test_value_is_compared_with_the_threshold(name, threshold):
    check = getattr(ThresholdChecks(), name)
    assert check(threshold)["result"] == MET
    assert check(threshold - 0.01)["result"] == BELOW


@pytest.mark.parametrize("name, _", CHECKS)
@pytest.mark.parametrize("value", [None, float("nan")])
def test_missing_value_is_neither_met_nor_below(name, _, value):
    assert getattr(ThresholdChecks(), name)(value)["result"] == NO_EVIDENCE


@pytest.mark.parametrize("name, _", CHECKS)
@pytest.mark.parametrize("value", [float("inf"), float("-inf"), -0.01, 100.01])
def test_a_value_outside_the_scale_was_not_measured(name, _, value):
    """An endless ratio comes from a group with a zero rate. It must not pass."""
    found = getattr(ThresholdChecks(), name)(value)
    assert (found["result"], found["value"]) == (NO_EVIDENCE, None)


def test_report_counts_results_and_makes_no_compliance_claim(tmp_path):
    checks = ThresholdChecks()
    checks.check_data_quality(100)
    checks.check_fairness(0.5)
    checks.check_explanation_fidelity(None)
    path = tmp_path / "report.json"
    report = checks.write_report(path)

    assert report["counts"] == {MET: 1, BELOW: 1, NO_EVIDENCE: 1}
    assert "not a statement of compliance" in report["note"]
    saved = path.read_text(encoding="utf-8")
    assert json.loads(saved) == report
    assert "complian" not in saved.replace(report["note"], "").lower()


def test_report_without_checks_shows_zero_counts(tmp_path):
    report = ThresholdChecks().write_report(tmp_path / "report.json")
    assert report["counts"] == {MET: 0, BELOW: 0, NO_EVIDENCE: 0}


@pytest.mark.parametrize("value", [np.float32(0.9), np.int64(1)])
def test_numpy_values_can_be_written(tmp_path, value):
    checks = ThresholdChecks()
    checks.check_fairness(value)
    checks.write_report(tmp_path / "report.json")
    saved = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert saved["details"]["fairness_ratio"]["value"] == pytest.approx(float(value))


@pytest.mark.parametrize("value", [True, False, np.bool_(True)])
def test_yes_or_no_is_not_a_measurement(value):
    assert ThresholdChecks().check_fairness(value)["result"] == NO_EVIDENCE
