"""One format for every local ballot measure, and a validator that refuses bad rows.

Every source parser in closecalls.votes returns a DataFrame with RAW_COLUMNS; finish() adds the derived
columns, checks the rows and returns (clean, rejected). Nothing is dropped silently: each rejected row keeps
its reason.
"""
from __future__ import annotations

import hashlib
import numpy as np
import pandas as pd

GOV_TYPES = {"municipality", "township", "county", "school_district", "special_district"}
MECHANISMS = {
    "property_tax", "bond", "levy_limit_override", "debt_exclusion", "capital_exclusion", "sales_tax",
    "income_tax", "other_tax", "budget", "alcohol", "cannabis", "land_use", "governance", "other",
}
MONEY = {
    "property_tax", "bond", "levy_limit_override", "debt_exclusion", "capital_exclusion", "sales_tax",
    "income_tax", "other_tax", "budget",
}
PURPOSES = {
    "schools", "roads", "public_safety", "parks_culture", "water_sewer", "health", "general", "other", "unknown",
}
NEW_OR_RENEWAL = {"new", "renewal", "unknown"}
AMOUNT_KINDS = {"annual_levy", "principal", "rate_mills", "rate_percent", "unknown"}

# column -> required?
RAW_COLUMNS = {
    "source": True,          # short id of the source, e.g. "ma_dls"
    "source_ref": True,      # enough to find the row again: file name + row or official id
    "state": True,           # two letters
    "date": True,            # election date, ISO
    "gov_name": True,        # as a person would write it: "Abington", not "TOWN OF ABINGTON"
    "gov_type": True,
    "district_kind": False,  # for special districts: fire, library, park, hospital, road, water_sewer, ...
    "county": False,
    "title": True,           # the measure's own description
    "mechanism": True,
    "purpose": True,
    "new_or_renewal": True,
    "amount": False,
    "amount_kind": False,
    "yes": True,
    "no": True,
    "threshold": True,       # percent yes needed to pass: 50, 55, 60, 66.6667
    "passed": True,          # the result
    "passed_basis": True,    # "official": the source states it; "computed": worked out from counts and threshold
}
PASSED_BASIS = {"official", "computed"}
MIN_VOTES = 20


def _required_share_met(yes, total, threshold):
    """Exact vote test. A simple majority needs more than half; a supermajority needs at least its share."""
    share = 100 * yes / total
    return np.where(np.isclose(threshold, 50), 2 * yes > total, share >= threshold - 1e-3)


def computed_result(yes, no, threshold):
    """Pass or fail from the counts, for sources that do not state the result."""
    total = yes + no
    return pd.Series(_required_share_met(yes, total.where(total > 0, 1), threshold), index=yes.index)


def content_ids(df: pd.DataFrame, key: list[str]) -> list[str]:
    """An id made from what the vote is (place, day, question, counts), so that it survives a rebuild of its list."""
    text = df[["source", *key]].astype({"date": str, "yes": float, "no": float}).astype(str).agg("|".join, axis=1)
    ids = [f"{s}-{hashlib.sha256(t.encode()).hexdigest()[:10]}" for s, t in zip(df["source"], text)]
    if len(set(ids)) < len(ids):
        raise ValueError("two votes got the same id")
    return ids


def finish(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    missing = [c for c, need in RAW_COLUMNS.items() if need and c not in raw]
    if missing:
        raise ValueError(f"parser did not supply {missing}")
    df = raw.copy()
    for c in RAW_COLUMNS:
        if c not in df:
            df[c] = pd.NA
    df = df[list(RAW_COLUMNS)].reset_index(drop=True)

    for c, allowed in [("gov_type", GOV_TYPES), ("mechanism", MECHANISMS), ("purpose", PURPOSES),
                       ("new_or_renewal", NEW_OR_RENEWAL), ("passed_basis", PASSED_BASIS)]:
        bad = set(df[c].dropna().unique()) - allowed
        if bad:
            raise ValueError(f"{c} has values outside the format: {sorted(map(str, bad))[:10]}")
    bad = set(df["amount_kind"].dropna().unique()) - AMOUNT_KINDS
    if bad:
        raise ValueError(f"amount_kind has values outside the format: {sorted(map(str, bad))[:10]}")

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    for c in ("yes", "no", "threshold", "amount"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["title"] = df["title"].astype("string").fillna("").str.replace(r"\s+", " ", regex=True).str.strip().str[:600]
    df["gov_name"] = df["gov_name"].astype("string").str.replace(r"\s+", " ", regex=True).str.strip()

    total = df["yes"] + df["no"]
    df["votes_cast"] = total
    df["yes_share"] = 100 * df["yes"] / total.where(total > 0)
    df["margin"] = df["yes_share"] - df["threshold"]
    # An exact tie at 50% fails, so it sits just on the "no" side rather than on the line.
    df.loc[np.isclose(df["margin"], 0) & np.isclose(df["threshold"], 50), "margin"] = -1e-6
    df["is_money"] = df["mechanism"].isin(MONEY)

    reason = pd.Series("", index=df.index, dtype="object")

    def reject(mask, why):
        reason[mask.fillna(True) & (reason == "")] = why

    reject(df["date"].isna(), "no date")
    reject((df["date"] < "1970-01-01") | (df["date"] > "2026-12-31"), "date out of range")
    reject(df["gov_name"].isna() | (df["gov_name"] == ""), "no government name")
    reject(df["yes"].isna() | df["no"].isna(), "no vote counts")
    reject((df["yes"] < 0) | (df["no"] < 0), "negative votes")
    reject(total < MIN_VOTES, f"fewer than {MIN_VOTES} votes")
    reject(df["threshold"].isna() | (df["threshold"] < 40) | (df["threshold"] > 80), "threshold missing or implausible")
    reject(df["passed"].isna(), "no official result")
    met = pd.Series(_required_share_met(df["yes"].fillna(0), total.where(total > 0, 1), df["threshold"].fillna(50)),
                    index=df.index)
    reject(df["passed"].fillna(False).astype(bool) != met, "official result contradicts the counts and threshold")
    key = ["state", "date", "gov_name", "gov_type", "title", "yes", "no"]
    reject(df.duplicated(key, keep="first"), "exact duplicate")

    # Shares such as 2/3 are stored rounded, so a measure that got exactly what it needed can land a hair on the wrong side.
    won = df["passed"].fillna(False).astype(bool)
    df.loc[(reason == "") & won & (df["margin"] < 0), "margin"] = 1e-6
    df.loc[(reason == "") & ~won & (df["margin"] >= 0), "margin"] = -1e-6

    rejected = df[reason != ""].assign(reason=reason[reason != ""])
    clean = df[reason == ""].copy()
    clean["passed"] = clean["passed"].astype(bool)
    clean = clean.sort_values(["state", "date", "gov_type", "gov_name", "title", "yes", "no"]).reset_index(drop=True)
    clean.insert(0, "vote_id", content_ids(clean, key))
    return clean, rejected


def report(clean: pd.DataFrame, rejected: pd.DataFrame) -> str:
    n = len(clean) + len(rejected)
    lines = [f"rows in: {n:,}   kept: {len(clean):,}   rejected: {len(rejected):,}"]
    for why, k in rejected["reason"].value_counts().items():
        lines.append(f"  rejected {k:,}: {why}")
    lines.append(f"dates: {clean['date'].min():%Y-%m-%d} to {clean['date'].max():%Y-%m-%d}   "
                 f"governments: {clean.groupby(['gov_type', 'gov_name']).ngroups:,}")
    lines.append(f"passed: {clean['passed'].mean():.1%}   within 2 points: {(clean['margin'].abs() < 2).sum():,}   "
                 f"within 5 points: {(clean['margin'].abs() < 5).sum():,}")
    for c in ("gov_type", "mechanism", "purpose", "new_or_renewal", "threshold", "passed_basis"):
        lines.append(f"{c}: " + ", ".join(f"{k}={v:,}" for k, v in clean[c].value_counts().head(12).items()))
    return "\n".join(lines)
