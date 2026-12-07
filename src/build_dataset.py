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
    """Read selected v-Dem cols from zip, rename, and keep years from START_YEAR onward."""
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
    df = df[df["year"] >= START_YEAR].reset_index(drop=True)

    # Put the columns in the same order as COLUMN_MAP
    return df[list(COLUMN_MAP.values())]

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
    summarize(df)


if __name__ == "__main__":
    main()