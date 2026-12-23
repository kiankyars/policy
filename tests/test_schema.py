import pandas as pd
import pytest

from closecalls.schema import finish


def row(**k):
    base = dict(source="t", source_ref="r1", state="MA", date="2001-05-01", gov_name="Rowley", gov_type="municipality",
                title="Library", mechanism="levy_limit_override", purpose="parks_culture", new_or_renewal="new",
                yes=751, no=750, threshold=50, passed=True, passed_basis="official")
    return {**base, **k}


def test_one_vote_win_is_kept_on_the_yes_side():
    clean, rej = finish(pd.DataFrame([row()]))
    assert len(clean) == 1 and clean.margin[0] > 0 and rej.empty


def test_a_tie_fails():
    clean, _ = finish(pd.DataFrame([row(yes=377, no=377, passed=False)]))
    assert clean.margin[0] < 0 and not clean.passed[0]


def test_two_thirds_threshold():
    clean, rej = finish(pd.DataFrame([row(yes=200, no=100, threshold=66.6667),
                                      row(source_ref="r2", yes=199, no=101, threshold=66.6667, passed=False)]))
    assert len(clean) == 2 and rej.empty
    assert clean.set_index("source_ref").margin["r1"] > 0            # exactly two thirds is a win, though 2/3 is stored rounded


def test_contradictions_are_rejected_with_a_reason():
    clean, rej = finish(pd.DataFrame([row(passed=False)]))
    assert clean.empty and "contradicts" in rej.reason.iloc[0]


def test_duplicates_and_tiny_votes_are_rejected():
    _, rej = finish(pd.DataFrame([row(), row(source_ref="r2"), row(source_ref="r3", yes=5, no=3)]))
    assert sorted(rej.reason) == ["exact duplicate", "fewer than 20 votes"]


def test_unknown_categories_stop_the_run():
    with pytest.raises(ValueError):
        finish(pd.DataFrame([row(purpose="skools")]))
