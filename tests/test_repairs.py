"""Repairs must hit exactly the vote they name, and the word rules must not touch their neighbors."""
import pandas as pd
import pytest

from closecalls import repairs

from conftest import needs_govs


def votes(**over):
    base = dict(source="oh_osba", date=pd.Timestamp("2017-11-07"), gov_id="S3904678", gov_type="school_district", county=None, yes=1234.0, no=1243.0,
                is_money=True, mechanism="property_tax", new_or_renewal="new", lowers=False, title="Levy - Current expenses (Additional)", votes_cast=2477.0)
    return pd.DataFrame([{**base, **over}])


def write(tmp_path, *lines):
    f = tmp_path / "repairs.csv"
    f.write_text("source,date,gov_id,yes,no,fix,value,why\n" + "\n".join(lines) + "\n")
    return f


@needs_govs
def test_a_repair_that_finds_no_vote_stops_the_run(tmp_path):
    f = write(tmp_path, "oh_osba,2017-11-07,S3904678,1234,1244,drop,,typo")
    with pytest.raises(ValueError, match="do not match"):
        repairs.apply(votes(), f)
    f = write(tmp_path, "tx_brb,2017-11-07,S3904678,1234,1244,drop,,another list, which is not loaded")
    assert len(repairs.apply(votes(), f)) == 1


@needs_govs
def test_each_kind_of_repair(tmp_path):
    two = pd.concat([votes(), votes()], ignore_index=True)
    assert len(repairs.apply(two, write(tmp_path, "oh_osba,2017-11-07,S3904678,1234,1243,drop one,,twice"))) == 1
    assert repairs.apply(votes(), write(tmp_path, "oh_osba,2017-11-07,S3904678,1234,1243,label,renewal,x")).new_or_renewal.item() == "renewal"
    assert repairs.apply(votes(), write(tmp_path, "oh_osba,2017-11-07,S3904678,1234,1243,lowers,,x")).lowers.item()
    moved = repairs.apply(votes(), write(tmp_path, "oh_osba,2017-11-07,S3904678,1234,1243,gov,M3931752,x"))
    assert moved.gov_id.item() == "M3931752" and moved.gov_type.item() == "township"


@pytest.mark.parametrize("title, mechanism, label", [
    ("Levy - Necessary requirements (New), $1,761,222, 7.3 mills", "property_tax", "renewal"),            # a substitute levy by law
    ("Current Expenses & Necessary Requirements (Combo) (New), 3.9 mills", "property_tax", "new"),
    ("Tax Levy - Avoid an operating deficit (Renewal/Decrease), 4.58 mills", "property_tax", "renewal"),
    ("Levy - General permanent improvements (Renewal/Increase), 1.5 mills", "property_tax", "new"),
    ("Issue debt: refinance State Trust Fund Loan dated 2002", "bond", "renewal"),
    ("Issue debt: refund debt; raze old elem school; repair buildings", "bond", "new"),
    ("Sidewalks [refund], proposition 2", "bond", "new"),
])
def test_labels_from_wording(title, mechanism, label):
    assert repairs.relabel(votes(title=title, mechanism=mechanism)).new_or_renewal.item() == label
