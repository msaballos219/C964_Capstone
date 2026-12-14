# C964 Capstone Project: Does anti-pluralist party strength lead to a decline in press-freedom?

### By Melvin Saballos

### Date: 12/2/2026

---

## Project Overview

<p>The focus of this project is to test if anti-pluralist or far-right party strength predict later press-freedom decline, and does disinformation add to it?</p>

## Building the dataset

1. Download the raw files listed in `data_raw/README.md` into `data_raw/`.
2. Create and activate a virtual environment, then install the packages:

   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. From the project root, build the clean data:

   ```powershell
   python src/build_dataset.py
   ```

   This checks the data, then writes `data_clean/country_year.csv` and `data_clean/project_data.db`.

## Project folders

| Folder | Contents |
| --- | --- |
| `data_raw/` | Original downloads (not in git; see its README) |
| `data_clean/` | Cleaned country-year data built by the script |
| `src/` | Python code for building the data |
| `notebooks/` | Exploration and checks |
| `app/` | Dashboard (coming in Phase 6) |
| `docs/` | Data dictionary and project documents |
