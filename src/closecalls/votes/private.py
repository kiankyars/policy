"""Titles that name a private person, or give the house number of one, and that no general rule finds. Readers met them one by one.

The table names the vote and the piece of its title that goes, never the name. It is applied after the ids are made, so the ids stay as they were.
"""
from __future__ import annotations

import re

import pandas as pd

CUTS = {
    "ma_dls-ad0fa2d321": [(r"(?<=Owned By ).+(?=-Title)", "A Private Person")],
    "ma_dls-a836f01412": [(r"(?<=Owned By ).+", "Private People")],
    "ma_dls-2b21093ecf": [(r"(?<=Owned By ).+", "A Private Person")],
    "ma_dls-41e08d5c5c": [(r"(?<=Owned By ).+(?=, Trustee)", "A Private Person")],
    "ma_dls-661fbc4fb9": [(r"(?<=Owned By The Heirs Of ).+", "A Private Person")],
    "oh_counties-8e19aa0f61": [(r"(?<=\(10am-midnight\) ).+?(?=, dba )", "a private person")],
    "ma_dls-32a12cf75e": [(r"^.+(?= Land Purchase)", "Private")],
    "ma_local-162fcc0cf3": [(r"(?<=insurance coverage to ).+?(?= and her dependents)", "the widow of a fallen firefighter")],
    "ct_local-d1c4b95237": [(r"(?<=Assessor's Map from ).+(?=, or current owner)", "private people")],
    "ct_local-b9dd68946b": [(r"(?<=on property of ).+(?= shown on Assessor)", "a private person")],
    "la_sos-82db6bf07b": [(r"(?<=beautification and overall benefit\.).*", "")],                              # runs on into the notice of an office, with its mail address
    "nh_sb2-a1c8eb6d08": [(r"(?<=purchase ).+?(?= in Sunapee on such terms)", "a private house and its land")],
    "nh_sb2-e7fcc92f0e": [(r"(?<=south end of property of ).+?(?=, north to)", "private people")],
    "nh_sb2-c652cad920": [(r"(?<=137 acres of ).+?(?= for an amount)", "private land")],
    "nh_sb2-94a93cd264": [(r"(?<=1999 Annual Report\.).*", "")],
    "nh_sb2-cbf9a79190": [(r"(?<=undeveloped land to )[^.]+\.[^.]+(?=\. Said strip)", "a private person"), (r"(?<=land of a private person), \d+ [A-Z][a-z]+ Street(?= \(Map)", "")],
    "nh_sb2-03d8bff7be": [(r"(?<= Cemetery\?).*", "")],
    "nh_sb2-f37652db21": [(r"(?<=square feet in size\.) 15 .*", "")],
    "nh_sb2-fdc88b10bb": [(r"(?<=transfer to a private person) of .+?(?=, all its right)", "")],
    "nh_sb2-1918d04778": [(r"(?<=We, a private person), of .+?(?= hereby petition)", "")],
    "nh_sb2-12feca5c73": [(r"(?<=agreement with a private person), .+?(?= for an easement)", "")],
    "nh_sb2-92046e47d9": [(r"(?<=a private person), \d+ [A-Z][a-z]+ Street(?=, Map)", "")],
    "nh_sb2-e347da7898": [(r"(?<=to an abutter), .+?(?=, value based)", "")],
    "nh_sb2-1e6a7ef79a": [(r"(?<=By Petition) - .+?(?=\))", "")],
    "nh_sb2-43023023e2": [(r"(?<=to ease ).+?(?= access to their property)", "the owners'")],
    "nh_sb2-1390fb2386": [(r"(?<=in the deed of ).+?(?= to the Town of New Boston)", "private people")],
    "nh_sb2-d1f0b67c0c": [(r'(?<="Lot C" to ).+?(?= \(As shown)', "a private trust")],
    "nh_sb2-e3b716a2b4": [(r"(?<=Submitted by Petition\)\.) .*", "")],
    "nh_sb2-04933d7bd4": [(r"(?<=COMMITTEE 10-0-1\]) Results: .*", "")],
    "nh_sb2-a0de96bba2": [(r"(?<=acquisition agreement with ).+?(?= to acquire)", "a private person")],
    "nh_sb2-cb19ae4916": [(r"(?<=for the ensuing year\?) .*", "")],
    "nh_sb2-358f9dfca7": [(r"(?<=look at the pool\. ).+?(?= headed this endeavor)", "Two people")],
    "nh_sb2-f64d0e4a7d": [(r"(?<=\(By Petition\)) .*", "")],
    "nh_sb2-8f7dec230f": [(r"(?<=3 votes to not recommend\.).*", "")],
    "nh_sb2-e1a84aca11": [(r"(?<=Draft 3) - .+?(?= 9/13/19)", ",")],
}


def cut(votes: pd.DataFrame) -> pd.Series:
    """The titles of a list, with those pieces cut. A piece that is not there any more is left alone, so it does no harm to do it twice."""
    title = votes["title"].copy()
    for i in votes.index[votes["vote_id"].isin(CUTS)] if "vote_id" in votes else ():
        for pattern, new in CUTS[votes.at[i, "vote_id"]]:
            title.at[i] = re.sub(pattern, new, title.at[i], flags=re.S)
    return title
