"""The matcher must link plain cases, use the county to separate twins, and refuse to guess."""
import pytest

from closecalls.geo import GOVS, load_govs, match_one, norm, place_keys, school_key

needs_govs = pytest.mark.skipif(not GOVS.exists(), reason="run build_govs first")


def test_names_are_normalised():
    assert norm("Mt. St. Helen's Twp") == "MOUNT SAINT HELENS TOWNSHIP"
    assert place_keys("CITY OF BENTON CITY") == ["BENTON CITY", "BENTON"]
    assert school_key("Fremont Unified")[0] == school_key("Fremont Union High")[0] == "FREMONT"
    assert school_key("Fremont Unified")[1] != school_key("Fremont Union High")[1]


@needs_govs
@pytest.mark.parametrize("args,expect", [
    (("MA", "municipality", "Abington"), "TOWN OF ABINGTON"),
    (("MA", "municipality", "Barnstable"), "BARNSTABLE"),
    (("WA", "municipality", "Benton City"), "CITY OF BENTON CITY"),
    (("LA", "county", "Orleans Parish"), "ORLEANS"),
    (("TX", "school_district", "Mart ISD"), "MART"),
    (("OH", "school_district", "Ada Exempted Village", "Hardin"), "ADA EXEMPTED VILLAGE"),
])
def test_plain_links(args, expect):
    gid, how = match_one(*args)
    assert gid, how
    names = " / ".join(load_govs().query("gov_id == @gid").name.str.upper())
    assert expect in names


@needs_govs
def test_county_separates_townships_with_one_name():
    a, _ = match_one("OH", "township", "Jackson Township", "Stark")
    b, _ = match_one("OH", "township", "Jackson Township", "Franklin")
    assert a and b and a != b


@needs_govs
def test_refuses_to_guess():
    gid, how = match_one("OH", "township", "Jackson Township")
    assert gid is None and how.startswith("ambiguous")
    gid, how = match_one("MA", "municipality", "Springfield Gardens Heights")
    assert gid is None


@needs_govs
def test_ids_are_unique():
    g = load_govs()
    assert g[g.kind != "school_district"].gov_id.is_unique
