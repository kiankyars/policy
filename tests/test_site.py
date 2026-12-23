"""What is published: titles without names of private people, one copy of each question, counties a reader can search for."""
import pandas as pd

from closecalls.site_data import county_name, short_title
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
