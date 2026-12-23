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


def test_merged_city_counties_are_found_by_the_citys_name():
    assert match_one("LA", "municipality", "Baton Rouge")[0] == "M2205000"
    assert match_one("LA", "municipality", "Lafayette")[0] == "M2240735"
    assert match_one("TN", "municipality", "Nashville")[0] == "M4752004"


def test_the_kind_of_school_district_decides_between_namesakes():
    assert match_one("CA", "school_district", "Jefferson Union High School District", "San Mateo County", 1995)[0] == "S0618930"
    assert match_one("CA", "school_district", "Jefferson Elementary School District", "San Mateo County", 1995)[0] == "S0618870"


def test_a_district_formed_later_is_not_chosen_for_an_earlier_vote():
    assert match_one("CA", "school_district", "Wiseburn Unified School District", "Los Angeles County", 2018)[0] == "S0601428"
    assert match_one("CA", "school_district", "Wiseburn Elementary School District", "Los Angeles County", 2005)[0] == "S0642990"


def test_several_counties_and_spaced_initials():
    a = match_one("TX", "school_district", "Moody ISD", "McLennan, Bell", 2015)[0]
    assert a is not None and a == match_one("TX", "school_district", "Moody I S D", "McLennan", 2015)[0]
