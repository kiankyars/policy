"""What is published: titles without names of private people, one copy of each question, counties a reader can search for."""
import pandas as pd
from conftest import needs_govs

from closecalls import site_data
from closecalls.site_data import close_votes, county_name, short_title
from closecalls.votes.common import without_names


def test_names_of_private_people_are_taken_out_and_names_of_schools_stay():
    got = without_names(pd.Series([
        "#4 Springfield 3-C - Corner Store - Filed by Pat A. Example", "Sunday Sales (Filed By: Pat Example, Store LLC)", "Salary Increase To Police Officer Pat Example Salary",
        "Payment Of Medical Expenses For Public Safety Officer, Pat Example", "to pay a benefit to Pat Example, the widow of fallen firefighter Sam Example, equal to 2/3 of his pay",
        "Charter received and filed by the City Clerk", "Dr. Pat Example Middle School Bonds", None])).tolist()
    assert got == ["#4 Springfield 3-C - Corner Store", "Sunday Sales", "Salary Increase To Police Officer Salary", "Payment Of Medical Expenses For Public Safety Officer",
                   "to pay a benefit to the widow of a fallen firefighter, equal to 2/3 of his pay", "Charter received and filed by the City Clerk", "Dr. Pat Example Middle School Bonds", ""]


def test_a_question_given_twice_is_shown_once():
    once = "Proposition No. 1 Bonds to Expand and Renovate Schools"
    assert short_title(f"{once} {once} The board adopted a resolution") == once
    assert short_title(once) == once
    assert short_title("SCHOOL BONDS FOR A NEW ROOF") == "School bonds for a new roof"
    assert short_title("word " * 60).endswith("word …") and len(short_title("word " * 60)) <= 172


def test_a_county_has_one_spelling():
    assert county_name("SUMMIT", None) == county_name("Summit County", None) == "Summit"
    assert county_name(None, "ST CLAIR|St. Clair County|MACOMB") == "St. Clair, Macomb"
    assert county_name(None, "BOSQUE|MCLENNAN COUNTY") == "Bosque, McLennan"
    assert county_name(None, None) == ""


@needs_govs
def test_the_finder_marks_votes_that_were_found_later_and_leaves_out_private_lists():
    def votes(*rows):
        d = pd.DataFrame(rows, columns=["source", "gov_name", "yes", "no", "threshold", "new_or_renewal"])
        d["vote_id"] = d["source"] + "-" + d["gov_name"]
        d["margin"] = 100 * d["yes"] / (d["yes"] + d["no"]) - d["threshold"]
        return d.assign(state="MI", gov_id="C26001", gov_type="county", date=pd.Timestamp("2020-11-03"), purpose="roads", mechanism="bond", title="Roads", passed=d["margin"] >= 0, usable=True,
                        set_aside=False, is_money=True, lowers=False)
    study = votes(("mi_treasury", "A", 101, 100, 50.0, "new"), ("landvote", "B", 101, 100, 50.0, "new"), ("mi_treasury", "C", 200, 100, 50.0, "new"))
    later = votes(("mi_counties", "D", 100, 100, 50.0, "new"), ("in_referendums", "E", 101, 100, 50.0, "new"), ("mi_counties", "F", 101, 100, 50.0, "renewal"),
                  ("mi_counties", "G", 121, 80, 60.0, "unknown"))
    got = close_votes(study, later)
    assert list(zip(got["gov_name"], got["later"], got["by"])) == [("D", 1, 0), ("G", 1, 1), ("A", 0, 1)]        # closest first; C is too far off, F a renewal
    assert set(close_votes(study, later, {"mi_treasury-A"})["gov_name"]) == {"D", "G"}                           # its count is known to be wrong


def test_votes_with_a_wrong_count_are_known_by_what_the_originals_showed(monkeypatch):
    t = pd.DataFrame([("tx_brb-1", "second right"), ("tx_brb-2", "study right"), ("tx_brb-3", "cannot tell"), ("az_stifel-4", "second right"), ("tx_brb-5", None), ("mi_treasury-6", "both partial")],
                     columns=["vote_id", "finding"])
    monkeypatch.setattr(site_data, "traced", lambda: t)
    out = site_data.known_wrong()
    assert {"tx_brb-1", "mi_treasury-6"} <= out and not out & {"tx_brb-2", "tx_brb-3", "az_stifel-4", "tx_brb-5"}         # az_stifel is a new list: its rows were mended
    read = pd.read_csv(site_data.ROOT / "data" / "extra" / "readers_votes.csv").set_index("vote_id")
    assert out - {"tx_brb-1", "mi_treasury-6"} == {*read.index[read["verdict"].eq("wrong")], *read.index[read["winner"].eq("open")], *site_data.OTHER_COUNT}
    assert {"mo_jackson-f491c2968c", "ne_counties-e4a7f4c716"} <= out                                            # Independence 30 won by eleven points; Rosalie ended 30 to 30
