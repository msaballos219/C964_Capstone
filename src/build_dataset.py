"""
Build clean country-year dataset from V-Dem v16 file.
"""
import sqlite3
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd


# Constants
ROOT = Path(__file__).resolve().parents[1] # build paths relative to this script
RAW_DIR = ROOT / "data_raw"
CLEAN_DIR = ROOT / "data_clean"

VDEM_ZIP = RAW_DIR / "V-Dem-CY-FullOthers-v16_csv.zip"
VDEM_VERSION = "v16"  # The version of the V-Dem data being used
VDEM_CSV = "V-Dem-CY-Full+Others-v16.csv"  # The file name inside of the zip

START_YEAR = 1990

CLEAN_CSV = CLEAN_DIR / "country_year.csv"  # Output file name
DB_PATH = CLEAN_DIR / "project_data.db"  # Output SQLite database file name
TABLE_NAME = "country_year"  # Table name in the SQLite database

PARTY_COLS = ["party_system_democracy", "gov_antiplural", "opp_antiplural"]
MAX_CARRY_YEARS = 5  # How many years to carry forward party system democracy and anti-pluralist scores
PARTY_LAST_YEAR = 2019  # Last year to carry forward party system democracy and anti-pluralist scores
# Keys are the columns being read and dictionary handles rename. 
# Must be kept in sync with docs/data_dictionary.md


COLUMN_MAP = {
    # Country identifiers
    "country_name": "country",
    "country_text_id": "iso3",
    "country_id": "vdem_id",
    "year": "year",

    # Outcome: higher = more media freedom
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


# Column groups used by run_checks(). Keep in sync with COLUMN_MAP.
ID_COLS = ["country", "iso3", "vdem_id", "year"]
OUTCOME_COLS = ["media_freedom", "media_freedom_low", "media_freedom_high"]
MEDIA_COLS = ["censorship_freedom", "harassment_freedom", "self_censorship_freedom",
              "media_fairness", "crit_media", "perspective_range"]
DSP_COLS = ["government_integrity", "party_integrity",
            "party_speech_integrity", "polarization_low"]

REQUIRED_COLS = ID_COLS + OUTCOME_COLS + MEDIA_COLS      # must never be missing
INDEX_COLS = OUTCOME_COLS + PARTY_COLS + ["electoral_democracy"]  # 0-1 scales
LATENT_COLS = MEDIA_COLS + DSP_COLS                      # expert-coded, about -4 to +4
LATENT_LIMIT = 5                                         # catches scale changes, not normal variation

# Digital Society Project file, used only by compare_with_dsp() as a cross-check
DSP_ZIP = RAW_DIR / "DigitalSocietyProject-v8-CSV.zip"
DSP_CSV = "DigitalSocietyProject-v8-CSV/DSP_CY_v8.csv"   # file name inside the zip
DSP_SOURCE_MAP = {"v2smgovdom": "government_integrity", "v2smpardom": "party_integrity",
                  "v2smpolhate": "party_speech_integrity", "v2smpolsoc": "polarization_low"}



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

def run_checks(df: pd.DataFrame, max_years: int, last_year: int) -> None:
    """Validate the cleaned table against rules that must always hold.

    Runs every check, then raises one ValueError listing all failures, so a
    problem in a future data release stops the build before anything is saved.
    """
    problems = []

    def check(passed: bool, msg: str) -> None:
        if not passed:
            problems.append(msg)

    # 1. Unique key: one row per country-year
    dups = df.duplicated(["iso3", "year"]).sum()
    check(dups == 0, f"{dups} duplicate country-year rows")

    # 2. Year filter worked
    check(df["year"].min() == START_YEAR,
          f"Year filter failed: earliest year is {df['year'].min()}, expected {START_YEAR}")

    # 3. Required columns have no missing values
    for col in REQUIRED_COLS:
        n = df[col].isna().sum()
        check(n == 0, f"{col}: {n} missing values")

    # 4. 0-1 indices stay in range (missing values are not out of range)
    for col in INDEX_COLS:
        bad = (~df[col].dropna().between(0, 1)).sum()
        check(bad == 0, f"{col}: {bad} values outside 0-1")

    # 5. Expert-coded indicators stay within +/- LATENT_LIMIT
    for col in LATENT_COLS:
        bad = (~df[col].dropna().between(-LATENT_LIMIT, LATENT_LIMIT)).sum()
        check(bad == 0, f"{col}: {bad} values outside -{LATENT_LIMIT} to {LATENT_LIMIT}")

    # 6. Outcome sits inside its own uncertainty bounds
    outside = ((df["media_freedom"] < df["media_freedom_low"]) |
               (df["media_freedom"] > df["media_freedom_high"])).sum()
    check(outside == 0, f"{outside} rows where media_freedom is outside its bounds")

    # 7. No party values after the data's last year
    late = df.loc[df["year"] > last_year, PARTY_COLS].notna().sum().sum()
    check(late == 0, f"{late} party values after {last_year}")

    # 8. Party values are never older than max_years
    age = df["years_since_election"].dropna()
    bad_age = (~age.between(0, max_years)).sum()
    check(bad_age == 0, f"{bad_age} rows with years_since_election outside 0-{max_years}")

    # 9. The source election is never in the future
    has = df["last_election"].notna()
    future = (df.loc[has, "last_election"] > df.loc[has, "year"]).sum()
    check(future == 0, f"{future} rows where last_election is after year")

    # 10. last_election and years_since_election are missing in exactly the same rows
    mismatch = (df["last_election"].isna() != df["years_since_election"].isna()).sum()
    check(mismatch == 0,
          f"{mismatch} rows where last_election and years_since_election disagree on missing")

    if problems:
        raise ValueError("Data checks failed:\n- " + "\n- ".join(problems))
    print(f"All data checks passed ({len(df):,} rows).")


def compare_with_dsp(df: pd.DataFrame, zip_path: Path = DSP_ZIP, csv_name: str = DSP_CSV) -> None:
    """Cross-check the disinformation and context columns against the separate DSP file.

    The same variables are included in the V-Dem file; this confirms they match
    the Digital Society Project release. Raises ValueError listing any mismatch.
    """
    if not zip_path.exists():
        raise FileNotFoundError(f"Missing {zip_path}. See data_raw/README.md.")

    with zipfile.ZipFile(zip_path) as z:
        with z.open(csv_name) as f:
            dsp = pd.read_csv(f, usecols=["country_text_id", "year"] + list(DSP_SOURCE_MAP),
                              low_memory=False)
    dsp = dsp.rename(columns={"country_text_id": "iso3", **DSP_SOURCE_MAP})
    dsp = dsp[dsp["year"] >= START_YEAR]

    merged = df[["iso3", "year"] + DSP_COLS].merge(
        dsp, on=["iso3", "year"], how="outer", suffixes=("_vdem", "_dsp"), indicator=True)

    problems = []
    dsp_only = (merged["_merge"] == "right_only").sum()
    if dsp_only:
        problems.append(f"{dsp_only} country-years in the DSP file are missing from V-Dem")

    both = merged[merged["_merge"] == "both"]
    for col in DSP_COLS:
        a, b = both[f"{col}_vdem"], both[f"{col}_dsp"]
        missing_differs = (a.isna() != b.isna()).sum()
        value_differs = ((a - b).abs() > 1e-9).sum()
        if missing_differs or value_differs:
            problems.append(f"{col}: {value_differs} different values, "
                            f"{missing_differs} rows missing in only one file")

    if problems:
        raise ValueError("DSP cross-check failed:\n- " + "\n- ".join(problems))
    print(f"DSP cross-check passed ({len(both):,} shared country-years match exactly).")


def summarize(df: pd.DataFrame) -> None:
    """Print a quick overview"""
    print(f"Rows: {len(df):,}   Columns: {df.shape[1]}")
    print(f"Years: {df['year'].min()}-{df['year'].max()}   "
          f"Countries: {df['iso3'].nunique()}")
    print("\nMissing values per column:")
    print(df.isna().sum().to_string())
    print("\nSample rows:")
    print(df[df["iso3"] == "USA"].tail(3).to_string(index=False))

def save_outputs(df: pd.DataFrame, csv_path: Path = CLEAN_CSV, db_path: Path = DB_PATH, table_name: str = TABLE_NAME) -> None:
    """Save the cleaned table to CSV and to a SQLite database.

    The database gets two tables:
        country_year  the cleaned data, with a unique index on (iso3, year)
        build_info    one row recording the source file, version, build time,
                      row count and year range
    """
    # Ensure the output directory exists
    csv_path.parent.mkdir(parents=True, exist_ok=True)

    # Save to CSV. Encoding utf-8. index=False to avoid writing the index as a separate column. Missing values written as empty cells.
    df.to_csv(csv_path, index=False, encoding='utf-8')
    print(f"Saved cleaned data to {csv_path}")

    # Save to SQLite database

    conn = sqlite3.connect(db_path)
    try:
        df.to_sql(table_name, conn, if_exists='replace', index=False)
        conn.execute(
            f'CREATE UNIQUE INDEX IF NOT EXISTS idx_country_year ON "{table_name}" ("iso3", "year")'
        )        
        # Save dataframe with build information to SQLite database, replacing the table if it already exists
        info = pd.DataFrame([{
            "source_file": VDEM_ZIP.name,
            "source_version": VDEM_VERSION,
            "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "row_count": len(df),
            "min_year": int(df["year"].min()),
            "max_year": int(df["year"].max()),
        }])
        info.to_sql("build_info", conn, if_exists="replace", index=False)

        conn.commit()
    finally:
        conn.close()
    print(f"Saved cleaned data to SQLite database at {db_path}, table '{table_name}'")


def main() -> None:
    df = load_vdem()
    df = carry_forward_party_system(df, PARTY_COLS, MAX_CARRY_YEARS, PARTY_LAST_YEAR)
    df = start_year_filter(df)
    run_checks(df, MAX_CARRY_YEARS, PARTY_LAST_YEAR)
    compare_with_dsp(df)
    summarize(df)
    save_outputs(df)
    


if __name__ == "__main__":
    main()