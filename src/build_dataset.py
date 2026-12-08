"""
Build clean country-year dataset from V-Dem v16 file.
"""
import zipfile

from pathlib import Path

import pandas as pd


# Constants
ROOT = Path(__file__).resolve().parents[1] #build path relative to script
RAW_DIR = ROOT / "data_raw"
CLEAN_DIR = ROOT / "data_clean"

VDEM_ZIP = RAW_DIR / "V-Dem-CY-FullOthers-v16_csv.zip"
VDEM_CSV = "V-Dem-CY-Full+Others-v16.csv"  # The file name inside of the zip

START_YEAR = 1990

PARTY_COLS = ["party_system_democracy", "gov_antiplural", "opp_antiplural"]
MAX_CARRY_YEARS = 5  # How many years to carry forward party system democracy and anti-pluralist scores
PARTY_LAST_YEAR = 2019  # Last year to carry forward party system democracy and anti-pluralist scores
# Keys are the columns being read and dictionary handles rename. 
# Must be kept in sync with docs/data_dictionary.md


COLUMN_MAP = {
    #country identifiers
    "country_name": "country",
    "country_text_id": "iso3",
    "country_id": "vdem_id",
    "year": "year",

    # if outcome is higher then more press freedom
    "v2x_freexp_altinf": "media_freedom",
    "v2x_freexp_altinf_codelow": "media_freedom_low",
    "v2x_freexp_altinf_codehigh": "media_freedom_high",

    # note that gov/opp columns run HIGH = MORE anti-pluralist,
    # despite the codebook name.
    "v2xpas_democracy": "party_system_democracy",
    "v2xpas_democracy_government": "gov_antiplural",
    "v2xpas_democracy_opposition": "opp_antiplural",

    # media context, disinformation and context cols
    "v2mecenefm": "censorship_freedom",
    "v2meharjrn": "harassment_freedom",
    "v2meslfcen": "self_censorship_freedom",

    "v2mebias": "media_fairness",
    "v2mecrit": "crit_media",
    "v2merange": "perspective_range",

    "v2smgovdom": "government_integrity",
    "v2smpardom": "party_integrity",

    "v2smpolhate": "party_speech_integrity",
    "v2smpolsoc": "polarization_low",
    "v2x_polyarchy": "electoral_democracy"

}



def load_vdem(zip_path: Path = VDEM_ZIP, csv_name: str = VDEM_CSV) -> pd.DataFrame:
    """Read the selected V-Dem columns from the zip and rename them.

    Loads all years; filtering to START_YEAR happens after party values are
    carried forward (see start_year_filter).
    """
    if not zip_path.exists():
        raise FileNotFoundError(
            f"Missing {zip_path}. Download it as instructed in data_raw/README.md."
        )

    wanted = list(COLUMN_MAP)

    with zipfile.ZipFile(zip_path) as z:
        # read header first so fails with message instead of pandas error
        with z.open(csv_name) as f:
            header = pd.read_csv(f, nrows=0).columns
        missing = [c for c in wanted if c not in header]
        if missing:
            raise KeyError(f"Columns not found in {csv_name}: {missing}")
        
        
        with z.open(csv_name) as f:
            df = pd.read_csv(f, usecols=wanted, low_memory=False)
    df = df.rename(columns=COLUMN_MAP)


    # Put the columns in the same order as COLUMN_MAP
    return df[list(COLUMN_MAP.values())]


def start_year_filter(df: pd.DataFrame) -> pd.DataFrame:
    """Filter the dataframe to only include rows from START_YEAR onward."""
    return df[df["year"] >= START_YEAR].reset_index(drop=True)

def carry_forward_party_system(df: pd.DataFrame, cols: list[str], max_years: int, last_year: int) -> pd.DataFrame:
    """Fill each country's years between elections with its most recent election's party scores.

    Values come from the last election year as a set, so a score that was missing
    at that election (for example, no government formed) stays missing. Values
    are carried at most `max_years` after the election and never past `last_year`.

    Adds two columns:
        last_election         year of the election the party values come from
        years_since_election  year - last_election
    """
    # Sort by country and year so filling runs forward in time within each country
    df = df.sort_values(by=["iso3", "year"]).reset_index(drop=True)
    original_order = list(df.columns)

    # An election year is any year with at least one party score
    is_election = df[cols].notna().any(axis=1)

    # Most recent election year for every row, never crossing between countries
    df["last_election"] = df["year"].where(is_election)
    df["last_election"] = df.groupby("iso3")["last_election"].ffill()

    # Copy all party scores from that election together
    elections = (df.loc[is_election, ["iso3", "year"] + cols]
                 .rename(columns={"year": "last_election"}))
    df = df.drop(columns=cols).merge(elections, on=["iso3", "last_election"], how="left")

    # Age of the values, then blank out values that are too old or past the data's end
    df["years_since_election"] = df["year"] - df["last_election"]
    too_old = (df["years_since_election"] > max_years) | (df["year"] > last_year)
    df.loc[too_old, cols + ["last_election", "years_since_election"]] = pd.NA

    # Whole-number years that allow missing values (capital-I Int64)
    df["last_election"] = df["last_election"].astype("Int64")
    df["years_since_election"] = df["years_since_election"].astype("Int64")

    # Restore the original column order, with the two new columns after the party scores
    insert_at = max(original_order.index(c) for c in cols) + 1
    new_order = (original_order[:insert_at]
                 + ["last_election", "years_since_election"]
                 + original_order[insert_at:])
    return df[new_order]


def summarize(df: pd.DataFrame) -> None:
    """Print a quick overview"""
    print(f"Rows: {len(df):,}   Columns: {df.shape[1]}")
    print(f"Years: {df['year'].min()}-{df['year'].max()}   "
          f"Countries: {df['iso3'].nunique()}")
    print("\nMissing values per column:")
    print(df.isna().sum().to_string())
    print("\nSample rows:")
    print(df[df["iso3"] == "USA"].tail(3).to_string(index=False))


def main() -> None:
    df = load_vdem()
    df = carry_forward_party_system(df, PARTY_COLS, MAX_CARRY_YEARS, PARTY_LAST_YEAR)
    df = start_year_filter(df)
    summarize(df)


if __name__ == "__main__":
    main()