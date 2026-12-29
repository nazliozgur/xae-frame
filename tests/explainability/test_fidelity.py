"""The SHAP check, tried on a linear model, where the exact SHAP values can be worked out by hand."""
import numpy as np
import pytest

from src.explainability.fidelity import FidelityChecker


@pytest.fixture
def linear():
    """With independent features, SHAP is weight * (x - mean) and the base value is the mean prediction."""
    x = np.random.default_rng(7).normal(3, 2, (200, 4))
    weights = np.array([0.5, -1.0, 2.0, 0.0])
    predictions = x @ weights + 10
    return predictions, weights * (x - x.mean(axis=0)), predictions.mean()


def test_exact_shap_values_add_up_to_the_prediction(linear):
    result = FidelityChecker().check_shap_fidelity(*linear)
    assert result["passes_threshold"] and result["max_error"] < 1e-9


def test_a_missing_base_value_fails_although_the_correlation_is_perfect(linear):
    predictions, values, base = linear
    assert np.corrcoef(predictions, values.sum(axis=1))[0, 1] > 0.999999
    result = FidelityChecker().check_shap_fidelity(predictions, values, 0.0)
    assert not result["passes_threshold"]
    assert result["mean_error"] == pytest.approx(abs(base))


def test_one_wrong_row_is_enough_to_fail(linear):
    predictions, values, base = linear
    values[5, 0] += 1
    result = FidelityChecker().check_shap_fidelity(predictions, values, base)
    assert not result["passes_threshold"] and result["max_error"] == pytest.approx(1)


def test_values_for_another_number_of_rows_are_refused(linear):
    predictions, values, base = linear
    with pytest.raises(ValueError):
        FidelityChecker().check_shap_fidelity(predictions, values[:-1], base)


def test_a_base_value_per_row_is_accepted_and_a_column_is_refused():
    """A column would be spread over every row: n values would turn into an n by n table and give a wrong error."""
    check = FidelityChecker().check_shap_fidelity
    assert check([1, 2], [[0], [0]], [1, 2])["max_error"] == 0
    assert check([1, 1], [[0], [0]], [1])["max_error"] == 0      # some explainers return a list with one value
    with pytest.raises(ValueError):
        check([1, 2], [[0], [0]], [[1], [2]])


@pytest.mark.parametrize("bad", [float("nan"), float("inf")])
def test_values_that_are_not_numbers_are_refused(bad):
    for args in (([bad], [[0]], 1), ([1], [[bad]], 1), ([1], [[0]], bad)):
        with pytest.raises(ValueError):
            FidelityChecker().check_shap_fidelity(*args)
