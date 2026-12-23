"""Compact working file for the reviewer: the new-money sample with the facts needed to cut it. Reads the study's linked data only."""
import os
os.environ.setdefault("OMP_NUM_THREADS", "1"); os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
import numpy as np, pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
HERE = f"{ROOT}/out/versions"          # working files; never part of the repository
os.makedirs(HERE, exist_ok=True)
REGION = {}
for r, states in dict(Northeast="CT ME MA NH RI VT NJ NY PA", Midwest="IL IN MI OH WI IA KS MN MO NE ND SD",
                      South="DE FL GA MD NC SC VA DC WV AL KY MS TN AR LA OK TX", West="AZ CO ID MT NV NM UT WY AK CA HI OR WA").items():
    for s in states.split():
        REGION[s] = r


def county_codes(gov_id):
    """County code of each government from the government list: my own version (code must belong to the state in the government's id)."""
    g = pd.read_parquet(f"{ROOT}/data/interim/govs.parquet")
    g = g.dropna(subset=["county_fips"]).drop_duplicates("gov_id").set_index("gov_id")["county_fips"].astype(str)
    c = gov_id.map(g)
    ok = c.notna() & (c.str[:2] == gov_id.str[1:3])
    return c.where(ok, gov_id)


def load():
    f = f"{HERE}/work.parquet"
    if os.path.exists(f):
        return pd.read_parquet(f)
    v = pd.read_parquet(f"{ROOT}/data/interim/wide.parquet")
    v["county_code"] = county_codes(v["gov_id"])
    # how many questions, of any kind, by this government that day; and in the county that day
    v["asked_that_day"] = v.groupby(["gov_id", "date"])["vote_id"].transform("size")
    v["county_that_day"] = v.groupby(["county_code", "date"])["vote_id"].transform("size")
    s = v[v["usable"] & v["is_money"] & (v["mechanism"] != "budget") & (v["new_or_renewal"] != "renewal") & ~v["lowers"]].copy()
    s = s.sort_values(["gov_id", "date", "vote_id"]).reset_index(drop=True)
    s["region"] = s["state"].map(REGION)
    s["first_day"] = s["date"].eq(s.groupby("gov_id")["date"].transform("min"))
    s["gov_days"] = s.groupby("gov_id")["date"].transform("nunique")
    s.to_parquet(f, index=False)
    return s


if __name__ == "__main__":
    s = load()
    print(s.shape, s["gov_id"].nunique(), s["state"].nunique(), (s["margin"].abs() < 5).sum())
    x = s[s["hv_3"].notna() & s["hv_trend"].notna() & (s["margin"].abs() <= 30)]
    print("with hv_3 and trend within 30:", len(x), (x["margin"] < 0).sum(), (x["margin"] >= 0).sum())
    print("passed agrees with margin sign:", (s["passed"] == (s["margin"] >= 0)).mean())
    print(s["region"].isna().sum(), s[["asked_that_day", "county_that_day"]].describe().round(1).to_string())
