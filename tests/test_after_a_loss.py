"""Second tries are found, measured against the first request, and not invented."""
import pandas as pd

from closecalls.after_a_loss import second_try


def test_the_next_question_for_the_same_purpose_is_compared_with_the_lost_one():
    q = lambda gov, date, margin, amount, purpose="schools": dict(gov_id=gov, date=pd.Timestamp(date), margin=margin, passed=margin > 0, amount=amount, purpose=purpose)
    v = pd.DataFrame([
        q("A", "2010-05-04", -1.0, 10e6), q("A", "2010-11-02", 3.0, 7e6), q("A", "2010-11-02", 1.0, 30e6),           # comes back for less; the other question is not the one
        q("B", "2010-05-04", -2.0, 10e6), q("B", "2011-05-03", 4.0, 10e6, "roads"), q("B", "2014-05-06", 4.0, 10e6),  # another purpose, then too late
        q("C", "2010-05-04", -0.5, 10e6), q("C", "2010-05-04", 2.0, 4e6),                                             # won a sister question the same day
        q("D", "2010-05-04", -9.0, 10e6), q("Z", "2020-05-05", 9.0, 10e6)])                                           # not close; sets the end of the record
    v = v.assign(vote_id=v.index.astype(str), state="OH", gov_type="school_district", mechanism="bond", amount_kind="principal", usable=True, set_aside=False,
                 is_money=True, new_or_renewal="new", lowers=False)
    t = second_try(v).set_index("gov_id")
    assert set(t.index) == {"A", "B"}
    assert t.loc["A", "asked"] and t.loc["A", "passed_next"] and t.loc["A", "request"] == "smaller" and round(t.loc["A", "months"]) == 6
    assert not t.loc["B", "asked"]
    assert t.loc["A", "won_later"] and t.loc["A", "won_same_kind"] and not t.loc["B", "won_later"]
    tax = second_try(v.assign(mechanism=["bond", "property_tax", "property_tax", *["bond"] * (len(v) - 3)])).set_index("gov_id")
    assert tax.loc["A", "won_later"] and not tax.loc["A", "won_same_kind"]                                                  # a tax after a bond is another kind of question
    unsure = second_try(v.assign(new_or_renewal=["new", "unknown", "unknown", *["new"] * (len(v) - 3)])).set_index("gov_id")
    assert t.loc["A", "won_known_new"] and unsure.loc["A", "won_later"] and not unsure.loc["A", "won_known_new"]             # might be a renewal
    again = second_try(v.assign(margin=[-1.0, -3.0, -4.0, *v["margin"][3:]], passed=[False] * 3 + [*v["passed"][3:]])).set_index("vote_id").loc["0"]
    assert again["asked"] and not again[["won_later", "won_same_kind", "won_known_new"]].any()                              # asked again and lost again
