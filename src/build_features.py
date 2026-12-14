"""Build the modeling table: add decline labels and features to the clean data.

Reads the country_year table that build_dataset.py writes to SQLite, adds:
    future_change       media_freedom in year t+3 minus year t (negative = decline),
                        rounded to V-Dem's 3-decimal precision
    decline_3y          1 if future_change <= -THRESHOLD, else 0; missing when
                        year t+3 is not in the data
    decline_3y_strict   the same with STRICT_THRESHOLD (robustness check)

Run from the project root, after build_dataset.py:
    python src/build_features.py
"""
import sqlite3

import pandas as pd

from build_dataset import DB_PATH, TABLE_NAME

# constants
HORIZON = 3
THRESHOLD = 0.05
STRICT_THRESHOLD = 0.10

TREND_COLS = [ # the 12 columns needed for the trend features, in order of their first year of availability
    # Base (1990 onward)
    "media_freedom",
    "censorship_freedom",
    "harassment_freedom",
    "self_censorship_freedom",
    "media_fairness",
    "crit_media",
    "perspective_range",
    "electoral_democracy",
    # Context (2000 onward)
    "party_speech_integrity",
    "polarization_low",
    # Disinformation (2000 onward)
    "government_integrity",
    "party_integrity",
]

# Feature groups. Each run in the results table combines these lists.
BASE_FEATURES = [
    "media_freedom", "censorship_freedom", "harassment_freedom",
    "self_censorship_freedom", "media_fairness", "crit_media",
    "perspective_range", "electoral_democracy",
    "media_freedom_chg3", "censorship_freedom_chg3", "harassment_freedom_chg3",
    "self_censorship_freedom_chg3", "media_fairness_chg3", "crit_media_chg3",
    "perspective_range_chg3", "electoral_democracy_chg3",
]
PARTY_FEATURES = ["party_system_democracy", "gov_antiplural", "opp_antiplural",
                  "years_since_election"]
CONTEXT_FEATURES = ["party_speech_integrity", "polarization_low",
                    "party_speech_integrity_chg3", "polarization_low_chg3"]
DISINFO_FEATURES = ["government_integrity", "party_integrity",
                    "government_integrity_chg3", "party_integrity_chg3"]

LABEL_COLS = ["decline_3y", "decline_3y_strict"]

# Built from future data so must never be used as a feature
FUTURE_COLS = ["future_change"] + LABEL_COLS


def add_labels(df: pd.DataFrame, horizon: int, threshold: float, strict_threshold: float) -> pd.DataFrame:
    """Add future_change and the two decline labels to a country-year table.

    For each row, compares media_freedom with the same country's value
    `horizon` years later. Rows whose future year is missing (the last
    `horizon` years, or a gap in a country's years) get missing labels,
    not 0. A decline of exactly `threshold` counts as a decline.
    """
    df = df.sort_values(["iso3", "year"]).reset_index(drop=True)
    future = df.groupby("iso3")["media_freedom"].shift(-horizon)

    # guard against gaps in the years
    future_year = df.groupby("iso3")["year"].shift(-horizon)
    future = future.where(future_year == df["year"] + horizon)

    df["future_change"] = (future - df["media_freedom"]).round(3)  # negative = decline
    df["decline_3y"] = (df["future_change"] <= -threshold).astype("Int64")
    df["decline_3y_strict"] = (df["future_change"] <= -strict_threshold).astype("Int64")

    # comparing NaN with a number returns false so blank them out
    df.loc[df["future_change"].isna(), "decline_3y"] = pd.NA
    df.loc[df["future_change"].isna(), "decline_3y_strict"] = pd.NA

    return df

def load_clean() -> pd.DataFrame:
    """Load the clean country_year table from the SQLite database.

    SQLite returns nullable whole-number columns as decimals, so
    last_election and years_since_election are converted back to Int64.
    """
    # read from database using sqlite3
    con = sqlite3.connect(DB_PATH)
    try:
        df = pd.read_sql(f"SELECT * FROM {TABLE_NAME}", con)
    finally:
        con.close()

    # Fix last_election and years_since_election columns to be integers
    df["last_election"] = df["last_election"].astype("Int64")
    df["years_since_election"] = df["years_since_election"].astype("Int64")

    return df

def add_trend_features(df: pd.DataFrame, cols: list[str], window: int) -> pd.DataFrame:
    df = df.sort_values(["iso3", "year"]).reset_index(drop=True)
    g = df.groupby("iso3")
    same_gap = g["year"].shift(window) == df["year"] - window     # gap guard
    for col in cols:
        df[f"{col}_chg{window}"] = (df[col] - g[col].shift(window)).where(same_gap).round(3)
    return df

# main function to print the counts
def main() -> None:
    """Load the clean data, add the labels and print the label counts."""
    
    df = load_clean()
    
    df = add_labels(df, HORIZON, THRESHOLD, STRICT_THRESHOLD)
    df = add_trend_features(df, TREND_COLS, HORIZON)

    # Print the labeled row count
    labeled_count = df["decline_3y"].notna().sum()
    print(f"Labeled row count: {labeled_count}")

    # Print the counts of each label
    decline_counts = df["decline_3y"].value_counts(dropna=False)
    strict_decline_counts = df["decline_3y_strict"].value_counts(dropna=False)

    print("\nCounts for 'decline_3y':")
    print(decline_counts)

    print("\nCounts for 'decline_3y_strict':")
    print(strict_decline_counts)


if __name__ == "__main__":
    main()