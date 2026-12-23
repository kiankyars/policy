"""The words of the main result follow the rule in docs/deviations.md, whatever the numbers are."""
import pandas as pd

from closecalls.explore import flip
from closecalls.report import credible, num, primary_words

row = lambda est, lo, hi: pd.Series(dict(est=est, lo=lo, hi=hi))


def test_the_words_follow_the_interval_and_name_a_disagreement():
    rise, none, small = row(0.012, 0.002, 0.022), row(0.004, -0.004, 0.012), row(0.003, 0.0005, 0.006)
    assert primary_words(rise, rise).endswith("by +1.2% (95% interval +0.2% to +2.2%).")
    assert primary_words(none, none).startswith("There is no clear effect") and "neighbors" not in primary_words(none, none)
    assert "the version that also holds the neighbors constant finds an effect of +0.3%" in primary_words(none, small)
    assert "finds no clear effect" in primary_words(rise, none)


def test_numbers_keep_their_unit_and_a_rounded_zero_has_no_sign():
    assert num(0.0004, "hv_3") == "0.0%" and num(-0.012, "pop_y5") == "−1.2%"
    assert num(-0.004) == "0.00" and num(-0.31) == "−0.31" and num(12.34) == "+12.3" and num(float("nan")) == ""


def test_a_question_that_forbids_is_turned_around():
    v = pd.DataFrame({"margin": [2.0, -3.0], "vote_id": ["a", "b"]})
    assert flip(v, pd.Series([True, False]))["margin"].tolist() == [-2.0, -3.0]


def test_one_failed_test_makes_a_number_not_credible_and_one_warning_is_named():
    tests = lambda *v: pd.DataFrame({"check": ["a", "b", "c"], "verdict": v})
    assert credible(tests("passes", "passes", "not judged")) == "passes all five"
    assert credible(tests("passes", "warning", "passes")) == "passes, with a warning (b)"
    assert credible(tests("passes", "not tested", "passes")) == "passes; could not be tested: b"
    assert credible(tests("fails", "warning", "passes")).startswith("**not credible** (a)")
