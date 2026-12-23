"""Rules that decide which budget records count."""
import numpy as np
import pandas as pd

from closecalls import panel
from closecalls.outcomes_wide import censuses, dip, item_missing, last_month, money_elsewhere, part_year


def test_a_dip_needs_normal_years_on_both_sides():
    rows = [("falls and returns", y, 50 if y != 2003 else 1) for y in range(2000, 2007)]
    rows += [("starts a tax", y, 0 if y < 2003 else 50) for y in range(2000, 2007)]
    rows += [("ends a tax", y, 50 if y < 2003 else 0) for y in range(2000, 2007)]
    rows += [("builds", y, 50) for y in range(2000, 2007)]
    d = pd.DataFrame(rows, columns=["gov_id", "fiscal_year", "tax"]).assign(total=100.0, price=1.0)
    d["tax"] = d["tax"].astype(float)
    d.loc[d["gov_id"].eq("builds") & d["fiscal_year"].eq(2003), "total"] = 1500.0          # a steady tax in a year of building
    hit = d[dip(d, "tax", "total", "price")]
    assert hit[["gov_id", "fiscal_year"]].values.tolist() == [["falls and returns", 2003]]


def test_an_empty_tax_item_does_not_count_as_zero():
    d = pd.DataFrame([(g, 1990 + k, 80.0, s if k != 2 else np.nan) for g, s in (("big item", 40.0), ("small item", 4.0)) for k in range(5)],
                     columns=["gov_id", "year", "property", "sales"]).assign(cpi_u=1.0)
    d["tax"] = d[["property", "sales"]].sum(axis=1)
    assert d[item_missing(d, ["property", "sales"])][["gov_id", "year"]].values.tolist() == [["big item", 1992]]


def test_the_censuses_around_a_vote():
    before, after = censuses(pd.Series(pd.to_datetime(["2000-03-07", "2000-11-07", "2005-04-01", "2005-05-03", "1998-06-01"])))
    assert before.tolist() == [1990, 2000, 2000, 2000, 1990] and after.tolist() == [2010, 2010, 2010, 2020, 2010]


def test_a_part_year_stands_far_below_its_neighbors_but_growth_does_not():
    d = pd.DataFrame([("grows", 1995 + k, 100.0 * 1.6 ** k) for k in range(8)] + [("opens", 1995 + k, 10.0 if k == 2 else 100.0) for k in range(5)],
                     columns=["gov_id", "year", "revenue"])
    assert d[part_year(d, "revenue")][["gov_id", "year"]].values.tolist() == [["opens", 1997]]


def test_the_closing_month_comes_from_the_nearest_record():
    r = pd.DataFrame({"gov_id": ["a", "a"], "fy_end": pd.to_datetime(["2000-06-30", "2012-12-31"])})
    v = pd.DataFrame({"gov_id": ["a", "a", "b"], "date": pd.to_datetime(["2001-05-01", "2011-05-01", "2005-05-01"])}, index=[7, 8, 9])
    assert last_month(r, v).to_dict() == {7: 6, 8: 12, 9: 12}


def test_votes_for_another_bodys_money_are_marked():
    v = pd.DataFrame([("ia_doe", "IA", "county", "1% sales tax"), ("ia_doe", "IA", "school_district", "bond"), ("ny_nysed", "NY", "school_district", "Library budget"),
                      ("ny_nysed", "NY", "school_district", None), ("oh_sos", "OH", "municipality", "library levy")], columns=["source", "state", "gov_type", "title"])
    assert money_elsewhere(v).tolist() == [True, False, True, False, False]


def test_townships_are_compared_with_townships_except_in_new_england(monkeypatch):
    kinds = {"M3900001": "municipality", "M3950001": "township", "M3950002": "township", "M2500001": "municipality", "M2550001": "township", "S3900001": "school_district"}
    monkeypatch.setattr(panel, "load_govs", lambda: pd.DataFrame({"gov_id": list(kinds), "kind": list(kinds.values())}))
    a, t1, t2, city, town, school = panel.peer_group(pd.Index(kinds))
    assert t1 == t2 != a and city == town and len({a, t1, city, school}) == 4
    assert np.issubdtype(type(a), np.integer)
