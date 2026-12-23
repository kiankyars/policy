"""One row per measure with every outcome attached. Knows nothing about which side won.

Column names: zc = Zillow city index, za = Zillow by ZIP, fh = FHFA tract index, hv = the plan's home-value measure
(Zillow city where it exists, FHFA elsewhere); _mK is K months after the vote, _yK is K years after. All changes are net of
the average change of the same kind of government in the same state over the same months or years.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import panel
from .panel import Budget, Series, prepare_votes, winsor

MONTHS = [-60, -48, -36, -24, -12, 0, 12, 24, 36, 48, 60, 72, 84, 96]
YEARS = [-5, -4, -3, -2, 0, 1, 2, 3, 4, 5, 6, 7, 8]
BUDGET_YEARS = [-3, -2, -1, 0, 1, 2, 3, 4, 5, 6]
BASE_M, BASE_Y = -3, -1
MIN_COVERAGE = 0.5
TRAITS = {"median_household_income": "log", "median_home_value": "log", "share_bachelors": "", "share_owner_occupied": "",
          "share_65plus": "", "share_under18": "", "share_white_nonhispanic": "", "vacancy_rate": ""}


def read(name: str, columns=None):
    f = panel.OUT / f"{name}.parquet"
    return pd.read_parquet(f, columns=columns) if f.exists() else None


# ------------------------------------------------------------------ home values
def home_values(v: pd.DataFrame, neighbors: bool = True) -> dict:
    gid, date, cols = v["gov_id"], v["date"], {}
    d = read("zhvi_city")
    if d is not None:
        s = city = Series(d, "log_index", "month", monthly=True, log=False)
        for m in MONTHS:
            cols[f"zc_m{m}"] = s.change(gid, date, BASE_M, m)
        cols["zc_trend"] = s.change(gid, date, -39, BASE_M)
        lv = Series(d, "zhvi", "month", monthly=True, log=True)
        cols["log_price"] = lv.at(lv.row(gid), lv.col(date) + BASE_M)
        cols["area_ratio"] = gid.map(d.drop_duplicates("gov_id").set_index("gov_id")["area_ratio"]).to_numpy(float)
    d = read("zhvi_area")
    if d is not None:
        cols["za_own"] = gid.map(d.groupby("gov_id")["own_share"].median()).to_numpy(float)
        s = Series(d[d["coverage"] >= MIN_COVERAGE], "log_index", "month", monthly=True, log=False)
        for m in MONTHS:
            cols[f"za_m{m}"] = s.change(gid, date, BASE_M, m)
        cols["za_trend"] = s.change(gid, date, -39, BASE_M)
    d = read("hpi_area")
    if d is not None:
        cols["fh_own"] = gid.map(d.groupby("gov_id")["own_share"].median()).to_numpy(float)
        s = tract = Series(d[d["coverage"] >= MIN_COVERAGE], "log_index", "year", monthly=False, log=False)
        for k in YEARS:
            cols[f"fh_y{k}"] = s.change(gid, date, BASE_Y, k)
        cols["fh_trend"] = s.change(gid, date, -4, BASE_Y)
    if "zc_m36" in cols and "fh_y3" in cols:
        has = np.isfinite(cols["zc_m36"]) & np.isfinite(cols["zc_trend"])
        for m, k in [(-60, -5), (-48, -4), (-36, -3), (-24, -2), (12, 1), (24, 2), (36, 3), (48, 4), (60, 5), (72, 6), (84, 7), (96, 8)]:
            cols[f"hv_{k}"] = np.where(has, cols[f"zc_m{m}"], cols[f"fh_y{k}"])
            if neighbors:      # the county's other places of that kind, same years, same index; `alone` marks places without any
                z = np.where(has, city.nearby(gid, date, BASE_M, m), tract.nearby(gid, date, BASE_Y, k))
                cols[f"near_{k}"], cols[f"alone_{k}"] = np.where(np.isfinite(z), z, 0.0), (~np.isfinite(z)).astype(float)
        cols["hv_trend"] = np.where(has, cols["zc_trend"], cols["fh_trend"])
        # The two years before the trend begins: what the look-alike method can be tested on, since it does not match on it.
        cols["hv_early"] = np.where(has, city.change(gid, date, -63, -39), tract.change(gid, date, -6, -4))
        cols["hv_source"] = np.where(has, "zillow city", np.where(np.isfinite(cols["fh_y3"]), "fhfa tract", None))
        # Does the index describe this government rather than a much wider area? 1 = exactly its own homes.
        cols["hv_own"] = np.where(has, np.minimum(1, 1 / cols["area_ratio"]), cols["fh_own"])
    return cols


# ------------------------------------------------------------------ people and building
# Offices whose figure repeats another place's or cannot be true.
_WRONG_OFFICE = "has the numbers of|have the numbers of|more homes than the place|one shared figure|the form went to"


def county_permits() -> pd.DataFrame | None:
    """Homes permitted by all offices of a county, by year.

    The county's own row in the permit panel holds its own office only, often just the unincorporated land, while a county
    vote binds everybody. Years in which offices holding a quarter of the homes did not answer are left out.
    """
    o = read("permits_offices", ["county", "year", "units_total", "units_reported", "months_reported", "link"])
    if o is None:
        return None
    o = o[~o["link"].str.contains(_WRONG_OFFICE)]
    t = o.groupby(["county", "year"], as_index=False).agg(units_total=("units_total", "sum"), units_reported=("units_reported", "sum"),
                                                          months_reported=("months_reported", "max"))
    t = t[(t["months_reported"] > 0) & (t["units_reported"] >= 0.75 * t["units_total"])].sort_values(["county", "year"])
    zero = t["units_total"].eq(0)
    run = (zero != zero.shift()).cumsum().astype(str) + t["county"]
    t["zero_years"] = zero.groupby(run).transform("sum")
    return t.assign(gov_id="C" + t["county"].astype(str), covers="whole county").drop(columns=["county", "units_reported"])


def censuses(date: pd.Series) -> tuple[pd.Series, pd.Series]:
    """The last census before a vote and the first one at least five years after it. Census day is the first of April."""
    census_day = lambda decade: pd.to_datetime(decade.astype(str) + "-04-01")
    decade, later = date.dt.year // 10 * 10, date + pd.DateOffset(years=5)
    then = later.dt.year // 10 * 10
    return decade - 10 * (date < census_day(decade)), then + 10 * (later > census_day(then))


def growth(v: pd.DataFrame, limits: dict | None = None) -> dict:
    """`limits` holds the values to which changes in population are pulled in; without it, the 1st and 99th percentile of the rows given."""
    gid, date, cols = v["gov_id"], v["date"], {}
    pull = lambda name, x: np.clip(x, *limits[name]) if limits and name in limits else winsor(x)
    pop = read("population")
    if pop is None:
        return cols
    pop = pop.sort_values("source").drop_duplicates(["gov_id", "year"])
    per = read("permits")
    if per is not None:
        # After 2020 a silent permit office gets made-up homes, and the population estimate turns them into people.
        late = per[per["year"].between(2020, 2024) & (per["months_reported"] == 0)].groupby("gov_id")["units_total"].agg(["size", "sum"])
        size = pop[pop["year"] == 2020].set_index("gov_id")["population"]
        made_up = late.index[(late["size"] >= 3) & (late["sum"] / size.reindex(late.index) > 0.01)]
        pop = pop[~(pop["gov_id"].isin(made_up) & (pop["year"] > 2020))]
    s = Series(pop, "population_linked" if "population_linked" in pop else "population", "year", monthly=False, log=True)
    # A town that burns down or floods would outweigh thousands of others, so extremes are pulled in, as for permits and budgets.
    for k in YEARS:
        cols[f"pop_y{k}"] = pull(f"pop_y{k}", s.change(gid, date, BASE_Y, k))
    cols["pop_trend"] = pull("pop_trend", s.change(gid, date, -4, BASE_Y))
    cols["pop_early"] = pull("pop_early", s.change(gid, date, -6, -4))
    # From the last census before the vote to the first one at least five years after it. The yearly estimates in between are
    # smoothed: what a census finds is spread over the whole decade before it, so part of an effect shows up before the vote.
    (before, after), cols["pop_census"] = censuses(date), np.full(len(v), np.nan)
    for (t, b, a), i in v.reset_index(drop=True).groupby([date.dt.year.to_numpy(), before.to_numpy(), after.to_numpy()]).indices.items():
        if b >= 1990 and a <= 2020:
            cols["pop_census"][i] = s.change(gid.iloc[i], date.iloc[i], b - t, a - t)
    cols["pop_census"] = winsor(cols["pop_census"])
    lv = Series(pop, "population", "year", monthly=False, log=True)
    cols["log_pop"] = lv.at(lv.row(gid), lv.col(date) + BASE_Y)
    if per is None:
        return cols
    own, whole = per[per["gov_id"].str.startswith("C")], county_permits()
    if whole is not None:
        per = pd.concat([per[~per["gov_id"].str.startswith("C")], whole], ignore_index=True)
    p = per[per["months_reported"] > 0].merge(pop[["gov_id", "year", "population"]], on=["gov_id", "year"])
    p = p[(p["population"] >= 100) & ~((p["zero_years"] >= 3) & (p["population"] > 10_000))]
    p["rate"] = 1000 * p["units_total"] / p["population"]
    s = Series(p, "rate", "year", monthly=False, log=False)
    # What each office covers, year by year. A county's total is judged by the county's own office, whose area is the one that changes.
    area = pd.concat([p[~p["gov_id"].str.startswith("C")], own[own["months_reported"] > 0]], ignore_index=True)
    area["code"] = pd.factorize(area["covers"].fillna(""))[0]
    c = Series(area, "code", "year", monthly=False, log=False)
    row, col = c.row(gid), c.col(date)
    codes = np.stack([c.at(row, col + k) for k in range(-6, 7)])

    def same_office(lo, hi):
        w = codes[lo + 6:hi + 7]
        high, low = np.where(np.isfinite(w), w, -1).max(axis=0), np.where(np.isfinite(w), w, 1e9).min(axis=0)
        return (high == low) | (high == -1)                      # -1: a county without an office of its own
    for name, before, after, span in [("permits_1to3", (-3, -1), (1, 3), (-3, 3)), ("permits_4to6", (-3, -1), (4, 6), (-3, 6)),
                                      ("permits_before", (-3, -1), (-6, -4), (-6, -1))]:
        x = s.window_change(gid, date, before, after, need=2)
        cols[name] = winsor(np.where(same_office(*span), x, np.nan))
    cols["permits_level"] = winsor(s.window_mean(gid, date, -3, -1, need=2))
    return cols


# ------------------------------------------------------------------ public money
def last_month(d: pd.DataFrame, v: pd.DataFrame) -> pd.Series:
    """The month in which the place's budget year ended in its record nearest to the vote; December where there is none."""
    r = d[["gov_id", "fy_end"]].dropna().sort_values("fy_end").rename(columns={"fy_end": "date"})
    r["date"], r["month"] = r["date"].astype("datetime64[ns]"), r["date"].dt.month
    q = v[["gov_id", "date"]].assign(i=range(len(v)), date=v["date"].astype("datetime64[ns]")).sort_values("date")
    m = pd.merge_asof(q, r, on="date", by="gov_id", direction="nearest").sort_values("i")
    return pd.Series(m["month"].fillna(12).astype(int).to_numpy(), index=v.index)


def dip(d: pd.DataFrame, part: str, whole: str, price: str, years: int = 6) -> pd.Series:
    """Records in which `part` falls under a tenth of its usual share of `whole`, and under a quarter of its usual amount in constant
    dollars, compared with the years before *and* the years after.

    Both sides are needed: a town without a tax before a vote and with one afterwards is the very thing we are looking for. The amount
    is needed too: a building year makes the share of a steady tax fall.
    """
    def low(value, least):
        x = d.assign(x=value).pivot(index="gov_id", columns="fiscal_year", values="x")
        x = x.reindex(columns=range(int(x.columns.min()), int(x.columns.max()) + 1))
        before = pd.concat([x.shift(k, axis=1) for k in range(1, years + 1)]).groupby(level=0).max()
        after = pd.concat([x.shift(-k, axis=1) for k in range(1, years + 1)]).groupby(level=0).max()
        low = (x < least * before) & (x < least * after)
        return low.to_numpy()[x.index.get_indexer(d["gov_id"]), x.columns.get_indexer(d["fiscal_year"].astype(int))]
    return pd.Series(low(d[part] / d[whole].where(d[whole] > 0), 0.1) & low(d[part] / d[price], 0.25), index=d.index)


def item_missing(d: pd.DataFrame, items: list[str], total: str = "tax") -> pd.Series:
    """School years in which an empty item was worth over a tenth of the total in the years beside it, and the total falls a tenth short."""
    x = d.sort_values(["gov_id", "year"])
    real = x[[*items, total]].div(x["cpi_u"], axis=0)
    beside = lambda c: pd.concat([real[c].groupby(x["gov_id"]).shift(k) for k in (-1, 1)], axis=1).mean(axis=1)
    usual, lost = beside(total), sum(beside(c).where(x[c].isna(), 0).fillna(0) for c in items)
    return (real[total].notna() & (lost > 0.1 * usual) & (real[total] < 0.9 * usual)).reindex(d.index)


def part_year(d: pd.DataFrame, col: str, least: float = 0.25) -> pd.Series:
    """Records far below the years on either side: a district's first or last months, not a small district that grew.
    A district's first or last record is judged by its one neighbor."""
    x = d.sort_values(["gov_id", "year"])[["gov_id", col]]
    beside = pd.concat([x.groupby("gov_id")[col].shift(1), x.groupby("gov_id")[col].shift(-1)], axis=1).min(axis=1)
    return (x[col] < least * beside).reindex(d.index)


def money_elsewhere(v: pd.DataFrame) -> pd.Series:
    """Votes that raise money for a body other than the one that held them, so that its budget cannot show the result:
    Iowa's sales taxes for schools, voted on county by county, and New York's public libraries, voted on by school district."""
    title = v["title"].fillna("")
    return (v["source"].eq("ia_doe") & v["gov_type"].eq("county")
            | v["state"].eq("NY") & v["gov_type"].eq("school_district") & title.str.contains("librar", case=False))


def budgets(v: pd.DataFrame) -> dict:
    """Percent of the pre-vote budget, by budget year relative to the one in which the vote fell."""
    cols = {}
    y, m, gid = v["date"].dt.year, v["date"].dt.month, v["gov_id"]

    def add(tag, mask, b: Budget, event, series: dict, window=(1, 3), need=2, by_year=True):
        i = np.flatnonzero(mask.to_numpy())
        for name, col in series.items():
            key = f"{tag}_{name}"
            full = np.full(len(v), np.nan)
            full[i] = winsor(b.effect(col, gid.iloc[i], event.iloc[i], window, need))
            cols[f"{key}_after"] = full
            if by_year:
                for k in BUDGET_YEARS:
                    full = np.full(len(v), np.nan)
                    full[i] = winsor(b.effect(col, gid.iloc[i], event.iloc[i], (k, k), 1))
                    cols[f"{key}_y{k}"] = full

    d = read("school_finance")
    if d is not None:
        d = d[~d["charter"].fillna(False).astype(bool) & ~part_year(d, "exp_current")].copy()
        taxes = ["rev_property_tax", "rev_local_or_state", "rev_parent_government", "rev_sales_tax", "rev_utility_tax", "rev_income_tax", "rev_other_tax"]
        d["tax"] = d[taxes].sum(axis=1, min_count=1)
        d["tax"] = d["tax"].mask(item_missing(d, taxes))
        b = Budget(d, "year", "exp_total", "cpi_u")
        event = y - (m <= 6)                                  # `year` is the autumn in which the school year starts
        add("sch", v["gov_type"].eq("school_district"), b, event,
            dict(tax="tax", spend="exp_total", current="exp_current", capital="exp_capital", debt="debt_end", state_aid="rev_state"))
        # Most bonds are sold in the budget year of the vote, so new borrowing is averaged from that year on.
        add("sch", v["gov_type"].eq("school_district"), b, event, dict(borrowed="debt_issued"), window=(0, 3), need=3)
        e = read("school_enrollment")
        e = e[~e["charter"].fillna(False).astype(bool) & (e["enrollment"] > 0)].copy()
        s = Series(e, "enrollment", "year", monthly=False, log=True)
        seg = Series(e, "segment", "year", monthly=False, log=False)
        is_s = v["gov_type"].eq("school_district").to_numpy()
        for k in (-3, 3, 5):
            same = seg.at(seg.row(gid), seg.col(event) + k) == seg.at(seg.row(gid), seg.col(event) - 1)
            cols[f"pupils_y{k}"] = np.where(is_s & same, s.change(gid, event, -1, k), np.nan)
        e["ptr"] = (e["enrollment"] / e["teachers_fte"]).where(e["teachers_fte"] > 0)
        e.loc[~e["ptr"].between(5, 40), "ptr"] = np.nan
        t = Series(e, "ptr", "year", monthly=False, log=False)
        cols["pupils_per_teacher_after"] = np.where(is_s, t.window_change(gid, event, (-3, -1), (1, 3), need=2), np.nan)

    town = v["gov_type"].isin(["municipality", "township", "county"])
    d = read("ma_finance")
    if d is not None:
        b = Budget(d, "fiscal_year", "exp_total", "cpi_u", need=1)
        add("ma", town & v["state"].eq("MA"), b, y + (m >= 7), dict(tax="levy_total", spend="exp_total", debt="debt_outstanding"))
    for st in ("ny", "pa", "ca"):
        d = read(f"local_finance_{st}")
        if d is None:
            continue
        d = d[d["fiscal_year"].notna() & ~d["suspect"].fillna(False).astype(bool)].drop_duplicates(["gov_id", "fiscal_year"])
        end = last_month(d, v)
        b = Budget(d, "fiscal_year", "exp_total", "cpi_u_fiscal_year")
        have = {k: c for k, c in dict(tax="taxes_total", spend="exp_total", capital="exp_capital", debt="debt_outstanding").items() if c in d}
        add(st, town & v["state"].eq(st.upper()), b, y + (m > end), have, by_year=False)
    d = read("local_finance")
    if d is not None:
        ok = d["fiscal_year"].notna() & d["fy_end_sure"].fillna(False).astype(bool) & ~d["suspect"].fillna(False).astype(bool)
        d = d[ok & d["exp_total"].notna()].drop_duplicates(["gov_id", "fiscal_year"])
        d["taxes_total"] = d["taxes_total"].mask(dip(d, "taxes_total", "exp_total", "cpi_u_fiscal_year"))
        end = last_month(d, v)
        # Full counts come every five years, so one figure in the five years before and one in the five after will do.
        b = Budget(d, "fiscal_year", "exp_total", "cpi_u_fiscal_year", before=(-5, -1), need=1)
        add("cog", town, b, y + (m > end), dict(tax="taxes_total", spend="exp_total", capital="exp_capital", debt="debt_outstanding"),
            window=(1, 5), need=1, by_year=False)
    # Massachusetts bills the Community Preservation surcharge outside the levy and spends it outside the general fund.
    preservation = v["title"].fillna("").str.contains("community preservation", case=False).to_numpy() & v["state"].eq("MA").to_numpy()
    for c in [c for c in cols if c.startswith("ma_")]:
        cols[c] = np.where(preservation, np.nan, cols[c])
    # The best single series for towns: the state's own yearly accounts where there are any, the federal count elsewhere.
    for name in ("tax", "spend", "capital", "debt"):
        x = cols.get(f"cog_{name}_after", np.full(len(v), np.nan)).copy()
        for st in ("ma", "ny", "pa", "ca"):
            z = cols.get(f"{st}_{name}_after")
            if z is not None:
                x = np.where(np.isfinite(z), z, x)
        cols[f"town_{name}_after"] = x
        if f"sch_{name}_after" in cols:
            cols[f"any_{name}_after"] = np.where(v["gov_type"].eq("school_district"), cols[f"sch_{name}_after"], x)
    away = money_elsewhere(v).to_numpy()
    return {c: np.where(away, np.nan, x) if x.dtype.kind == "f" else x for c, x in cols.items()}


# ------------------------------------------------------------------ who lives there
def traits(v: pd.DataFrame) -> dict:
    d = read("traits")
    if d is None:
        return {}
    d = d[d["population"] > 0].astype({"vintage": "int64"}).sort_values("vintage")
    q = v[["gov_id", "date"]].assign(i=range(len(v)), y=(v["date"].dt.year - 1).astype("int64")).sort_values("y")      # a vintage that ended before the vote
    m = pd.merge_asof(q, d[["gov_id", "vintage", "land_area_sqmi", "population", *TRAITS]], left_on="y", right_on="vintage", by="gov_id")
    m = m.sort_values("i")
    out = {}
    for c, how in TRAITS.items():
        x = m[c].to_numpy(float)
        out[f"t_{c}"] = np.log(np.where(x > 0, x, np.nan)) if how == "log" else x
    people = m["population"].to_numpy(float)
    out["t_log_pop"] = np.log(np.where(people > 0, people, np.nan))
    with np.errstate(divide="ignore", invalid="ignore"):
        out["t_density"] = np.log(m["population"].to_numpy(float) / m["land_area_sqmi"].to_numpy(float))
    out["t_density"][~np.isfinite(out["t_density"])] = np.nan
    return out


def homes_total(v: pd.DataFrame) -> dict:
    """Dollars that all homes of the place were worth in the year before the vote: homes times the typical home's value.

    The survey nearest before the vote gives both figures, or the first one after it where there is none before (school
    districts have none until 2010). The FHFA index moves the value to the year before the vote.
    """
    d = read("traits", ["gov_id", "vintage", "housing_units", "median_home_value"])
    if d is None:
        return {}
    d = d.dropna().astype({"vintage": "int64"}).sort_values("vintage")
    q = v[["gov_id"]].assign(i=range(len(v)), y=(v["date"].dt.year - 1).astype("int64")).sort_values("y")
    back = pd.merge_asof(q, d, left_on="y", right_on="vintage", by="gov_id")
    ahead = pd.merge_asof(q, d, left_on="y", right_on="vintage", by="gov_id", direction="forward")
    m = back.where(back["vintage"].notna(), ahead).sort_values("i")
    value = m["median_home_value"].to_numpy(float)
    h = read("hpi_area")
    if h is not None:
        s = Series(h, "log_index", "year", monthly=False, log=False)
        row = s.row(v["gov_id"])
        middle = m["vintage"].replace({2010: 2008, 2016: 2014, 2023: 2021}).fillna(0).astype(int)          # surveys span five years
        move = s.at(row, (m["y"].astype(int) - s.t0).to_numpy()) - s.at(row, (middle - s.t0).to_numpy())
        value = value * np.exp(np.where(np.isfinite(move), move, 0))
    return {"homes_total": m["housing_units"].to_numpy(float) * value}


def build(sources=None) -> tuple[pd.DataFrame, pd.DataFrame]:
    v, log = prepare_votes(sources)
    v = v[v["gov_type"] != "special_district"].reset_index(drop=True)
    # Everything a school district asks for is for schools, whatever words it uses (a stadium, an arts center).
    v.loc[v["gov_type"].eq("school_district"), "purpose"] = "schools"
    cols = {}
    for part in (home_values, growth, budgets, traits, homes_total):
        cols.update(part(v))
    return pd.concat([v, pd.DataFrame(cols, index=v.index)], axis=1), log
