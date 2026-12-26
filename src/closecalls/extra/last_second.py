"""Lists of votes that exist, held against second records that nobody had used (docs/extra_sources_plan.md, section 2).

wisconsin()   wi_dpi beside the election reports of Milwaukee, Chippewa, Richland, Washington and Adams counties
iowa()        votes on local sales taxes in ia_counties and ia_measures beside the state's sheet of the taxes in force
texas()       votes on bonds of school districts, cities and counties in tx_brb beside the table of the debts that followed
texas_more()  the same with four names of bonds that the first list missed; writes no file
minnesota()   votes on local sales taxes in mn_sos beside two papers of the state House and the revenue department's chart of the taxes in force
missouri()    votes on property taxes in mo_jackson, mo_more_counties and mo_st_charles beside the state auditor's table of the highest rates allowed

What the reports of Wisconsin print stands in last_second_wi.csv, typed from the reports, with the address of each. The other functions read a
state's table and say by a rule what must be in it after a win and after a loss. Each rule was written down, with the time, before any count or winner
of those votes was looked at (the words are in the text under each function). No vote was chosen by its share of yes votes.

    python -m closecalls.extra.last_second wisconsin
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pandas as pd

from ..panel import load_votes
from .common import NEARLY_ALL, PUBLIC, SECOND, compare, share_covered
from .web import DIR

HERE = Path(__file__).parent
OURS = ["vote_id", "source", "date", "gov_id", "gov_name", "gov_type", "title", "yes", "no", "yes_share", "passed", "threshold", "margin"]


def extra(*names: str) -> pd.DataFrame:
    return pd.concat([pd.read_csv(PUBLIC / f"{n}.csv.gz", parse_dates=["date"], low_memory=False, dtype={"gov_id": str, "county": str, "covers": str}) for n in names], ignore_index=True)


def judged(study: pd.DataFrame, t: pd.DataFrame, name: str, address: str = "") -> pd.DataFrame:
    """Write the votes that a table could judge. t has vote_id, answer (what the table shows), passed_2 (the winner that follows) and rule.

    address: of the table, unless t has a column source_ref_2 with one for each vote.
    """
    t = t if "source_ref_2" in t else t.assign(source_ref_2=address)
    m = study[OURS].merge(t[["vote_id", "answer", "shows", "rule", "passed_2", "source_ref_2"]], on="vote_id", validate="1:1")
    m["same_winner"] = m["passed"].astype(bool) == m["passed_2"].astype(bool)
    m = m.sort_values(["date", "gov_name", "vote_id"])
    m.to_csv(SECOND / f"{name}.csv", index=False)
    near, won = m["margin"].abs() < 5, m["passed"].astype(bool)
    print(f"{name}: {len(m)} votes judged, {int(m['same_winner'].sum())} fit, a coin would fit {len(m) / 2:g}; won {won.sum()} (fit {int(m.loc[won, 'same_winner'].sum())}), "
          f"lost {(~won).sum()} (fit {int(m.loc[~won, 'same_winner'].sum())}); within 5 points {near.sum()} (fit {int(m.loc[near, 'same_winner'].sum())})")
    return m


def wisconsin() -> pd.DataFrame:
    """Reports of election night, nearly all of them. School boards do their own canvass, and counties do not print it.

    A county's report has the voters of that county only. Districts with at least 99.5% of their residents there are in the main file, the others in
    the file of parts. On a day with two questions of one district the reports say "Referendum I" and "II" without the subject. Then no partner is
    chosen. Where both questions have the same winner in both records, the winner is right whichever is which, and that is all the pair says.
    """
    study = load_votes(["wi_dpi"])
    t = pd.read_csv(HERE / "last_second_wi.csv", dtype={"county": str}, parse_dates=["date"])
    t = t.assign(state="WI", gov_type="school_district", mechanism="levy_limit_override", title=t["question"],
                 source_ref=t["url"] + " : " + t["question"].str.slice(0, 90))
    m = compare(study, t.drop(columns=["county", "question", "url", "file"]).assign(county=""), "wi_dpi_vs_last_counties")
    county = dict(zip(t["source_ref"], t["county"]))
    # days with two questions of one district
    left = t[~t["source_ref"].isin(m["source_ref_2"])].assign(day=lambda d: d["date"])
    more = []
    for (gov, day), theirs in left.groupby(["gov_name", "date"]):
        ours = study[study["gov_name"].eq(gov) & study["date"].eq(day)]
        won = set(theirs["yes"] > theirs["no"])
        if len(ours) == len(theirs) and len(won) == 1 and set(ours["passed"]) <= {True, False} and ours["gov_id"].notna().all():
            seen = "; ".join(f"{q}: {y} to {n}" for q, y, n in zip(theirs["question"], theirs["yes"], theirs["no"]))
            for r in ours.itertuples():
                more.append({**{c: getattr(r, c) for c in ("gov_id", "date", "source_ref", "title", "yes", "no", "yes_share", "passed", "amount", "vote_id", "source", "gov_name", "threshold", "margin")},
                             "source_ref_2": theirs["url"].iloc[0], "title_2": seen, "passed_2": won == {True}, "how": f"{len(ours)} questions that day with one winner, so no partner is needed",
                             "same_winner": bool(r.passed) == (won == {True})})
                county[theirs["url"].iloc[0]] = theirs["county"].iloc[0]
        else:
            print("not paired:", gov, day.date(), len(ours), "in the list,", len(theirs), "in the report", won)
    m = pd.concat([m, pd.DataFrame(more)], ignore_index=True).sort_values(["date", "gov_id", "vote_id"])
    m["share_of_residents_counted"] = [round(share_covered(g, county[s]), 3) for g, s in zip(m["gov_id"], m["source_ref_2"])]
    whole = m["share_of_residents_counted"] >= NEARLY_ALL
    m[whole].drop(columns="share_of_residents_counted").to_csv(SECOND / "wi_dpi_vs_last_counties.csv", index=False)
    m[~whole].to_csv(SECOND / "wi_dpi_vs_last_counties_parts.csv", index=False)
    for name, d in (("whole district", m[whole]), ("part of the district", m[~whole])):
        near = d["margin"].abs() < 5
        print(f"{name}: {len(d)} votes, {int(d['same_winner'].sum())} with the same winner; within 5 points {near.sum()}, same winner {int(d.loc[near, 'same_winner'].sum())}; "
              f"with counts {d['yes_2'].notna().sum()}, equal {(d['yes'].eq(d['yes_2']) & d['no'].eq(d['no_2'])).sum()}, within 0.1 point {(d['points_apart'] <= .1).sum()}, within 1 point {(d['points_apart'] <= 1).sum()}")
    return m


BLOCKS = {  # cities that touched each other and voted as one, where the title of the vote does not name them all
    "BLACK HAWK": ["CEDAR FALLS", "ELK RUN HEIGHTS", "EVANSDALE", "HUDSON", "RAYMOND", "WATERLOO"], "Altoona and Bondurant": ["ALTOONA", "BONDURANT"],
    "Clive and Urbandale": ["CLIVE", "URBANDALE", "WAUKEE", "WEST DES MOINES"], "Muscatine and Fruitland": ["MUSCATINE", "FRUITLAND"],
    "Des Moines and": ["DES MOINES", "WEST DES MOINES", "URBANDALE", "CLIVE", "WINDSOR HEIGHTS", "JOHNSTON", "PLEASANT HILL"], "Metro Block": ["CEDAR RAPIDS", "MARION", "HIAWATHA", "ROBINS"]}
MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"


def iowa() -> pd.DataFrame:
    """The state's sheet has, for every city and for the open country of every county: tax yes or no, F (the day the tax in force began), and a last day
    for some. It shows the taxes in force on 1 January 2027.

    Law (Iowa Code 423B.1 and 423B.6): each city and the open country decide for themselves. Cities that touch each other are one area, and the sum of
    their votes decides; not so in Johnson County in May 2009 (a law for that one vote) and in Polk, Johnson and Dallas counties from 2019 on. A tax
    begins on 1 January or 1 July, at least 90 days after the vote; older ones on the first day of a quarter.

    W = the day the ballot names; if that is less than 90 days after the vote, the next 1 January or 1 July that is not; if the words name no day, any
    first day of a quarter from 40 days to 18 months after the vote.
    came          F lies in W.
    went on       F lies before the vote and the tax is in force, and the words name a first day before 2027, or no first day and the sheet has no last
                  day, or the sheet's last day is the one the ballot names. A tax cannot be imposed twice, so the question was if it goes on.
    did not come  no tax, or F later than W.
    A win fits "came" and "went on", a loss fits "did not come". A vote on ending the tax: the other way round.
    Not judged: another vote on the tax of the same place in between, in either list (the one that brought F does not count); after a vote whose words
    name no first day, any later vote; a last day on the ballot after which the tax may have run out; a first day after the day of the sheet; a sheet's
    last day that the words do not name; no first day in the sheet; a block whose cities differ in the sheet.
    """
    import openpyxl

    study = extra("ia_counties", "ia_measures")
    study = study[study["title"].str.contains("local option sales and services tax|repeal of the local sales tax", case=False)].reset_index(drop=True)
    plain = lambda x: re.sub(r"[^A-Z ]", "", str(x).upper()).strip()
    sheet, number = {}, {}
    book = openpyxl.load_workbook(DIR / "last_second" / "ia_local_option_taxes.xlsx", read_only=True, data_only=True)
    for r in book["LOST by County"].iter_rows(min_row=4, values_only=True):
        if r[1]:
            county, on = r[1].strip().upper(), r[3] == "YES"
            sheet[county, plain(r[2])] = (on, pd.Timestamp(r[8]) if on else pd.NaT, pd.Timestamp(r[9]) if r[9] else pd.NaT)
            number[f"19{2 * int(r[0]) - 1:03d}"] = county

    def day(text: str, last: bool) -> pd.Timestamp:
        if m := re.search(rf"^({MONTHS})(?: \d+,)? (\d{{4}})", text):
            d = pd.Timestamp(f"{m[1]} 1 {m[2]}")
        else:
            d = pd.Timestamp(f"{'December' if last else 'January'} 1 {text[:4]}")
        return d + pd.offsets.MonthEnd(0) if last else d

    votes = []
    for r in study.itertuples():
        county = number.get(str(r.covers)[:5]) or str(r.county).upper()
        if "nincorporated" in r.gov_name:
            cities = ["UNINCORPORATED"]
        elif m := re.search(r".*tax: (.*?),? which vote as one block", r.title):
            cities = [plain(c) for c in re.split(r", | and ", m[1])]
        elif r.gov_type == "special_district":
            cities = next(v for k, v in BLOCKS.items() if k in r.gov_name or k == county)
            county = "DALLAS" if "WAUKEE" in cities else county
        else:
            cities = [plain(r.gov_name)]
        date = rf"((?:{MONTHS})(?: \d+,)? \d{{4}}|(?:19|20)\d\d)"
        a = re.search(rf"(?:from|starting|on|effective) {date}", r.title)
        b = re.search(rf"(?:to|until) {date}", r.title)
        first, last = day(a[1], False) if a else pd.NaT, day(b[1], True) if b else pd.NaT
        if county == "JOHNSON" and cities == ["SWISHER"] and r.date == pd.Timestamp("2025-03-04"):
            first = pd.Timestamp("2025-07-01")  # so says the ballot on the county's page of that vote
        far = r.date + pd.Timedelta(days=90)
        if pd.isna(first):
            w = [d for d in pd.date_range(r.date + pd.Timedelta(days=40), r.date + pd.DateOffset(months=18)) if d.day == 1 and d.month in (1, 4, 7, 10)]
        else:
            w = [first if first >= far else next(d for d in pd.date_range(far, periods=400) if d.day == 1 and d.month in (1, 7))]
        votes.append(dict(vote_id=r.vote_id, date=r.date, county=county, cities=cities, first=first, last=last, w=w, ends="repeal of the local sales tax" in r.title))

    now = pd.Timestamp("2027-01-01")
    f = lambda d: f"{d.day} {d:%B %Y}"

    def one(v: dict, city: str) -> tuple:
        if (v["county"], city) not in sheet:
            return "not judged", "the place is not in the sheet"
        on, F, stop = sheet[v["county"], city]
        same = [q for q in votes if q["county"] == v["county"] and city in q["cities"] and q is not v]
        later = [q for q in same if q["date"] > v["date"]]
        if on and F.year == 1900:
            return "not judged", "the sheet has no first day"
        if pd.notna(v["first"]) and v["first"] > now:
            return "not judged", "the first day on the ballot comes after the day of the sheet"
        if v["ends"]:
            if [q for q in later if not on or q["date"] < F]:
                return "not judged", "another vote on the same tax later"
            return ("did not come", "no tax" if not on else f"tax in force since {f(F)}, after the vote") if not on or F > v["date"] else ("went on", f"tax in force since {f(F)}")
        if on and F in v["w"]:
            if [q for q in same if q["date"] != v["date"] and F in q["w"]]:
                return "not judged", "two votes could have brought this tax"
            return "came", f"tax in force since {f(F)}"
        if on and F <= v["date"]:
            if pd.notna(v["first"]):
                if [q for q in later if q["date"] < v["first"]]:
                    return "not judged", "another vote on the same tax in between"
                return "went on", f"tax in force since {f(F)}, it did not stop at the first day on the ballot, {f(v['first'])}"
            if later:
                return "not judged", "another vote on the same tax later, and the words name no first day"
            if pd.notna(stop) and stop != v["last"]:
                return "not judged", "the sheet has a last day that the words do not name"
            return "went on", f"tax in force since {f(F)}, " + ("no last day" if pd.isna(stop) else f"last day {f(stop)} as on the ballot")
        if pd.notna(v["last"]) and v["last"] < now and (not on or F > v["last"]):
            return "not judged", "the tax may have run out on the last day on the ballot"
        if not on:
            return ("not judged", "another vote on the same tax later") if later else ("did not come", "no tax on 1 January 2027")
        brought = [q for q in later if F in q["w"]][-1:]
        if F < v["w"][0] or [q for q in later if q["date"] < F and q not in brought]:
            return "not judged", "another vote on the same tax in between"
        return "did not come", f"tax in force since {f(F)}, too late for this vote" + (f" (the vote of {f(brought[0]['date'])} fits that day)" if brought else "")

    out = []
    for v in votes:
        a = [one(v, c) for c in v["cities"]]
        answer = a[0][0] if len({x[0] for x in a}) == 1 else "not judged"
        shows = "; ".join(dict.fromkeys(x[1] for x in a)) if answer == a[0][0] else "the cities of the block differ in the sheet"
        out.append(dict(vote_id=v["vote_id"], answer=answer, shows=shows, passed_2=(answer != "did not come") != v["ends"], w=" to ".join(dict.fromkeys(f(d) for d in (v["w"][0], v["w"][-1])))))
    t = pd.DataFrame(out)
    print(t["answer"].value_counts().to_string(), t.loc[t["answer"] == "not judged", "shows"].value_counts().to_string(), sep="\n")
    t["rule"] = t["answer"].map({"came": "came: after a win the tax begins on the first day on the ballot, or within 18 months, and it did (DAYS)",
                                 "went on": "went on: the tax was in force before the vote, so the question was if it goes on; after a win it does not stop",
                                 "did not come": "did not come: after a win the tax would have begun then, and would still have that first day (DAYS)"})
    t["rule"] = [str(r).replace("DAYS", w) for r, w in zip(t["rule"], t["w"])]
    ends = set(v["vote_id"] for v in votes if v["ends"])
    t.loc[t["vote_id"].isin(ends), "rule"] = "a vote on ending the tax: after a win there is no tax, or a later one; after a loss the old one goes on"
    return judged(study, t[t["answer"] != "not judged"], "ia_sales_taxes_vs_state_sheet", "https://revenue.iowa.gov/media/195/download?inline (Iowa Department of Revenue, local option taxes, effective 1 January 2027, sheet LOST by County)")


REVIEWS = {2001: "2001121344365", 2002: "2002-123", 2003: "2003-124", 2004: "2004-102", 2005: "2005-103", 2006: "2006-88", 2007: "2007-91", 2008: "2008-101", 2009: "2010-19",
           2010: "2010-168", 2011: "2011-118", 2012: "2013-012"}  # the auditor's yearly reviews of property tax rates: tax year -> file


def missouri() -> pd.DataFrame:
    """The State Auditor prints for every local authority and purpose the ceiling of its property tax, the highest rate allowed, in dollars per 100
    dollars of assessed value. last_second_mo.csv has the ceilings beside each question. They are from the yearly reviews (tax years 1999 to 2012) and
    the database (2013 to 2025).

    Rates are set by 1 September. first_year = the year of the vote if it was held before that day, else the next one. before and after = the ceiling
    in the year before first_year and in first_year, for the purpose the question names, with the rows for a tax of a few years. voted = the rise in the
    words; for "raised to N" it is N less the ceiling before.
    came          the ceiling rose by at least half of the voted amount; with steps: by half of the first step, or by half of all by the last year.
    did not come  it rose by at most a quarter.
    A win fits "came", a loss fits "did not come". The end of the rollback for the state sales tax does not show in the ceiling. For these eight votes
    the reviews' lists of districts whose voters gave it up decide.
    Not judged: a rise in between; no amount in the words; a tax that goes on when another ends; no rate for one of the two years; an amount below 3
    cents and below a tenth of the ceiling; two questions for the same purpose and first year when the ceiling rose, since it is not known which won.
    """
    study = extra("mo_jackson", "mo_more_counties", "mo_st_charles")
    t = pd.read_csv(HERE / "last_second_mo.csv")
    print(t["not_judged"].value_counts().to_string())
    t = t[t["not_judged"].isna()]
    out = []
    for r in t.itertuples():
        if isinstance(r.waiver, str):
            answer, shows = r.waiver.split(": ", 1)
        else:
            rise, late = r.after - r.before, r.at_last - r.before
            came = rise >= r.voted / r.steps / 2 - 1e-9 or late >= r.voted / 2 - 1e-9
            answer = "came" if came else "did not come"
            assert came or max(rise, late) <= r.voted / 4 + 1e-9, r
            shows = f"{r.purpose}: ceiling {r.before:.4f} in tax year {r.first_year - 1}, {r.after:.4f} in {r.first_year}" + (f", {r.at_last:.4f} in {int(r.last_year)}" if r.last_year > r.first_year else "") + f" ({r.paper}); voted: {r.voted:.4f} more" + (f" in {int(r.steps)} steps" if r.steps > 1 else "")
        where = [f"https://auditor.mo.gov/Repository/Press/{REVIEWS[int(y)]}.pdf" for y in re.findall(r"review for (\d{4})", r.paper)]
        if "database" in r.paper:
            where.append("https://auditor.mo.gov/TaxRates")
        out.append(dict(vote_id=r.vote_id, answer=answer, shows=shows, passed_2=answer == "came", source_ref_2="Missouri State Auditor, property tax rates: " + " and ".join(where or ["https://auditor.mo.gov/AuditReport/Reports"])))
    t = pd.DataFrame(out)
    t["rule"] = t["answer"].map({"came": "came: the ceiling rose by at least half of the voted amount in the first tax year after the vote (or the reviews list the vote among those that gave up the rollback), so it won",
                                 "did not come": "did not come: the ceiling rose by at most a quarter of the voted amount (or the reviews' list has another election), so it lost"})
    print(t["answer"].value_counts().to_string())
    return judged(study, t, "mo_property_taxes_vs_auditor_rates")


# House Research, 7 May 2019: "Local option sales tax questions that passed in 2018 general election", with the share of yes votes
HOUSE = {"Avon": 68.21, "Blue Earth": 60.68, "Cambridge": 61.63, "Detroit Lakes": 65.69, "Elk River": 64.85, "Glenwood": 56.11, "International Falls": 62.78, "Perham": 66.04, "Rogers": 51.00,
         "Scanlon": 67.28, "Sauk Centre": 51.87, "Two Harbors": 69.96, "Virginia": 68.84, "West St. Paul": 59.90, "Willmar": 61.06, "Worthington": 66.53}
# House Research, October 2019: taxes and changes of taxes with the words "approved at the 2016 (Duluth: 2017) general election"
BRIEF = {2016: ["Mankato", "Hermantown", "New Ulm", "North Mankato", "Fairmont", "Fergus Falls", "New London", "Spicer", "Clay"], 2017: ["Duluth"]}
# questions to keep, lengthen or use in another way a tax that was in force: the chart does not show their result
GOES_ON = [("St. Cloud", 2022), ("Edina", 2023), ("Marshall", 2023), ("Rochester", 2023), ("Avon", 2024), ("Excelsior", 2024), ("Oakdale", 2024)]


def minnesota() -> pd.DataFrame:
    """Votes of cities and counties on a sales tax of their own. Two papers of the House's research office (above) and the revenue department's chart of
    local taxes with their first and last days, for the first quarter of 2027 (last_second_mn.csv has the rows of the places that voted; only general
    sales taxes, not those on transit, lodging or food).

    Up to 2018 a place asked its voters first and the legislature after that. Since 2019 the law comes first, then the vote, with a question of its own
    for each project. A tax begins on the first day of a quarter.
    2018          won if the House's list of the questions that passed has it, else lost.
    2016, 2017    won if the House's brief names that election as the one that approved the tax or its change, or if a tax or a higher rate began
                  before the end of the second year after the vote; else lost. Albert Lea asked for a longer life of its tax, and it outlived its last day.
    2021 to 2024  won if a tax or a higher rate began in the year after the vote, else lost.
    Not judged: several questions of one place on one day when a tax came, since it is not known which won (if none came, all lost); GOES_ON.
    """
    study = load_votes(["mn_sos"])
    study = study[study["mechanism"].eq("sales_tax")]
    chart = pd.read_csv(HERE / "last_second_mn.csv", parse_dates=["first_day", "last_day"])
    f = lambda d: f"{d.day} {d:%B %Y}"
    out, left = [], []
    for r in study.itertuples():
        y, n = r.date.year, int((study["gov_id"].eq(r.gov_id) & study["date"].eq(r.date)).sum())
        a, b = {2016: ("2017-01-01", "2018-12-31"), 2017: ("2018-01-01", "2019-12-31"), 2018: ("2019-07-01", "2020-12-31")}.get(y, (f"{y + 1}-01-01", f"{y + 1}-12-31"))
        rows = chart[chart["place"].eq(r.gov_name)]
        new = rows[rows["first_day"].between(a, b)]
        shows = "; ".join(f"{q.rate:g}% from {f(q.first_day)}" + (f" to {f(q.last_day)}" if pd.notna(q.last_day) else "") for q in rows.itertuples()) or "no general sales tax"
        came, words = len(new) > 0, "revenue department's chart: " + shows
        if y == 2018:
            if (r.gov_name in HOUSE) != came:
                print("House's list and chart differ:", r.gov_name, words)
            came, words = r.gov_name in HOUSE, ("on the House's list of 2018 with {:.2f}% yes; ".format(HOUSE[r.gov_name]) if r.gov_name in HOUSE else "not on the House's list of 2018; ") + words
        elif r.gov_name in BRIEF.get(y, []):
            came, words = True, f"House's brief of 2019: approved at the {y} general election; " + words
        elif (r.gov_name, y) == ("Albert Lea", 2016):
            came, words = True, words + "; it was to end after 15 years"
        if (r.gov_name, y) in GOES_ON:
            left.append("goes on, not shown by the chart")
        elif n > 1 and came:
            left.append("several questions on one day, and a tax came")
        else:
            out.append(dict(vote_id=r.vote_id, answer="came" if came else "did not come", shows=words, passed_2=came, share_2=HOUSE.get(r.gov_name) if y == 2018 else None,
                            rule=("on the House's list of the questions that passed on 6 November 2018 = won, not on it = lost" if y == 2018 else
                                  f"a tax or a higher rate began from {f(pd.Timestamp(a))} to {f(pd.Timestamp(b))}" + (", or the House's brief names this election as the one that approved it" if y < 2018 else "") + " = won, none = lost")))
    print(pd.Series(left).value_counts().to_string())
    t = pd.DataFrame(out)
    m = judged(study, t.drop(columns="share_2"), "mn_sales_taxes_vs_state_lists", "https://www.house.mn.gov/comm/docs/4a77a538-dbbe-45c8-9ebf-fc9baeceabd3.pdf ; https://www.house.mn.gov/hrd/pubs/localsal.pdf ; "
               "https://www.revenue.state.mn.us/sites/default/files/2026-11/local-sales-and-use-tax-chart-1st-quarter-2027.pdf")
    s = m.merge(t.dropna(subset="share_2")[["vote_id", "share_2"]], on="vote_id")
    print(len(s), "with a share in the House's list,", int((s["yes_share"] - s["share_2"]).abs().lt(.006).sum()), "equal; the others:", s.loc[(s["yes_share"] - s["share_2"]).abs().ge(.006), ["gov_name", "yes_share", "share_2"]].values.tolist())
    return m


def texas_answers(study: pd.DataFrame, more: bool = False) -> pd.DataFrame:
    """What the debt table says about each vote, by the rule under texas(). Reads no count and no winner.

    more: also four names of bonds that the first list missed ("GO & Ref Bonds", "GO Ser", "GO Txbl Ser", "Unl Tax School Bonds"), see texas_more().
    """
    d = pd.read_csv(DIR / "last_second" / "tx_debt_issues.csv", dtype={"governmentid": str}, parse_dates=["closingdate"])
    d = d[d["governmenttype"].isin(["ISD", "CITY", "COUNTY"]) & d["pledgetype"].eq("GO")]
    name, school = d["issuancename"].astype(str), d["governmenttype"].eq("ISD")
    other = name.str.contains(r"\bCO\b|Notes?\b|Contr Oblig|\bRev\b|MTN|Warrant|Certificate|Pension|(?:Impr|Improvement) Ref(?:unding)? Bond", regex=True)
    new = name.str.contains(r"\bImpr|Improvement", regex=True) | (name.str.contains(r"Bonds?\b", regex=True) & ~name.str.contains(r"\bRef\b|Refunding", regex=True)) | name.str.contains(r"Road (?:& Ref )?Bonds?", regex=True)
    missed = more & (school & name.str.contains(r"^Unl Tax School Bonds", regex=True) | ~school & name.str.contains(r"^GO (?:& Ref Bonds|(?:Txbl )?Ser )", regex=True))
    d = d[(school & name.str.contains(r"School ?(?:Bldg|Building)|Schoolhouse", regex=True) & ~name.str.contains(r"MTN|Maint", regex=True)) | (~school & new & ~other) | missed]
    d["base"] = d["governmentname"].str.replace(r"(?<=ISD)[a-e]$", "", regex=True).str.upper()
    d["twin"] = d["governmentname"].str.contains(r"ISD[a-e]$", regex=True)
    kind = {"school_district": "ISD", "municipality": "CITY", "county": "COUNTY"}
    all_votes = study.assign(key=study["gov_type"] + "|" + study["gov_name"].str.upper() + "|" + study["county"].astype(str))
    days = all_votes.groupby("key")["date"].apply(lambda s: sorted(set(s)))
    out = []
    v = all_votes[all_votes["gov_type"].isin(list(kind)) & all_votes["date"].between("2015-09-01", "2023-08-31")]
    here = v.groupby(["key", "date"])["vote_id"].transform("size")
    for r, n in zip(v.itertuples(), here):
        o = dict(vote_id=r.vote_id, questions=n, next=None, window="", why="", answer="not judged", shows="")
        if re.search(r"\[refund\]|Maintenance|ousing", r.title):
            out.append({**o, "why": "refunding, maintenance notes or housing"})
            continue
        mine = d[d["governmenttype"].eq(kind[r.gov_type]) & d["base"].eq(r.gov_name.upper()) & (~d["twin"] | d["county"].str.upper().eq(str(r.county).split("/")[0].upper()))]
        a, b = r.date + pd.Timedelta(days=20), r.date + pd.DateOffset(years=2)
        later, before = [x for x in days[r.key] if x > r.date], [x for x in days[r.key] if r.date - pd.DateOffset(years=5) <= x < r.date]
        o["next"] = later[0] if later else None
        if later:
            b = min(b, later[0] + pd.Timedelta(days=20))
        got = mine[mine["closingdate"].between(a, b)].sort_values("closingdate")
        o["window"] = f"{a:%Y-%m-%d} to {b:%Y-%m-%d}"
        if len(got):
            o["shows"] = "; ".join(f"{q.issuancename}, closed {q.closingdate:%Y-%m-%d}, {q.principal:,.0f} dollars at the end of the first year" for q in got.head(3).itertuples())
            o.update(why="several questions on one day, and a bond came") if n > 1 else o.update(why="another bond vote in the five years before") if before else o.update(answer="came")
        elif b - r.date < pd.Timedelta(days=183):
            o["why"] = "the next vote came within six months"
        else:
            after = mine[mine["closingdate"] > b].sort_values("closingdate")
            o.update(answer="did not come", shows="no such bond" + (f"; the next one closed {after['closingdate'].iloc[0]:%Y-%m-%d}" if len(after) else " in the table at all" if mine.empty else ""))
        out.append(o)
    return pd.DataFrame(out)


def texas() -> pd.DataFrame:
    """Close votes on bonds of school districts, cities and counties in tx_brb beside the same agency's table of every issue of debt that a local
    government owed at the end of a fiscal year from 2016 to 2025. Only issuer, county, name, purpose, pledge, closing day and principal were asked for.

    Bonds that are paid from a tax of their own need a vote. Certificates of obligation, tax notes, maintenance tax notes, time warrants, revenue bonds
    and refunding do not. So only these names count: for schools "School Bldg", "School Building", "Schoolhouse"; for cities and counties bonds with
    the pledge GO that bring new money. Votes from 1 September 2015 to 31 August 2023. The window runs from 20 days after the vote to two years after
    it, or to 20 days after the next bond vote of the same government.
    came          such a bond closed in the window: the vote won.
    did not come  none did, and the window is at least six months long: the vote lost.
    Not judged: several questions on one day when a bond came (if none came, all lost); a bond came, but there was another bond vote in the five years
    before; no bond, but the next vote came within six months; questions on refunding, maintenance notes or housing.
    """
    study = load_votes(["tx_brb"])
    t = texas_answers(study)
    print(t.loc[t["why"].ne(""), "why"].value_counts().to_string())
    t = t[t["answer"] != "not judged"].assign(passed_2=lambda q: q["answer"].eq("came"))
    t["shows"] = t["shows"] + " (window " + t["window"] + ")"
    t["rule"] = t["answer"].map({"came": "came: a new bond of the kind that needs a vote closed in the window, and there was no other question that could have brought it, so the vote won",
                                 "did not come": "did not come: no new bond of the kind that needs a vote closed in the window, so the vote lost"})
    m = judged(study, t, "tx_brb_vs_debt_table", "https://data.texas.gov/d/3qmf-seku (Texas Bond Review Board, debt outstanding by issuance, local, by year)")
    for k, q in m.groupby("gov_type"):
        near = q["margin"].abs() < 5
        print(k, len(q), "judged,", int(q["same_winner"].sum()), "fit; within 5 points", int(near.sum()), "judged,", int(q.loc[near, "same_winner"].sum()), "fit")
    return m


def texas_more() -> None:
    """The same with the four names that were seen only after the winners were known. Prints the count and writes no file: the pair file keeps the first run."""
    study = load_votes(["tx_brb"])
    t = texas_answers(study, more=True)
    m = t[t["answer"] != "not judged"].merge(study[["vote_id", "passed", "margin"]], on="vote_id")
    fit, won, near = m["answer"].eq("came").eq(m["passed"].astype(bool)), m["passed"].astype(bool), m["margin"].abs() < 5
    print(len(m), "judged,", int(fit.sum()), "fit; won", int(won.sum()), "of which", int(fit[won].sum()), "fit; lost", int((~won).sum()), "of which", int(fit[~won].sum()), "fit; within 5 points", int(near.sum()), "of which", int(fit[near].sum()), "fit")


if __name__ == "__main__":
    globals()[sys.argv[1]]()
