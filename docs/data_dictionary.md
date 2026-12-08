# Data Dictionary

Project: Does anti-pluralist party strength predict a decline in press freedom?
Last updated: December 8, 2026

## Unit of analysis

One row = one country in one year (country-year). Analysis years: 1990 onward. The V-Dem v16 file has 6,383 country-years for 1990-2025, covering 181 countries.

## Sources

| Short name | Dataset | Version | File (in data_raw/) |
| --- | --- | --- | --- |
| V-Dem | Varieties of Democracy, Country-Year Full+Others | v16 (March 2026) | V-Dem-CY-FullOthers-v16_csv.zip |
| DSP | Digital Society Project (also included inside the V-Dem file) | v8 (March 2026) | DigitalSocietyProject-v8-CSV.zip |
| V-Party | Varieties of Party Identity and Organization | v2 (2022) | CPD_V-Party_CSV_v2.zip |
| RSF | Reporters Without Borders World Press Freedom Index (World Bank Data360 copy) | 2002-2025 | RWB_PFI.csv |

All variables below except RSF come from the single V-Dem v16 file. The DSP disinformation variables and the V-Dem party-system indices are already included in it, so no separate DSP or V-Party merge is needed. The DSP and V-Party files are kept for reference and checking.

## How to read the columns

- **Clean name**: the column name in data_clean/ and the database, set by COLUMN_MAP in src/build_dataset.py. Media and context names read in the positive direction (higher = better), matching the "Higher means" column.
- **Scale**: "0-1 index" means 0 is lowest and 1 is highest. "Latent (about -4 to +4)" means an expert-coded indicator converted by V-Dem's measurement model to an interval scale centered near 0.
- **Higher means**: which direction is "better" for democracy and free media. Values are stored in their original direction; only the dashboard flips labels.
- **Years** and **countries** are what the v16 file actually contains (checked December 2, 2026), not what the codebook states.

## Identifiers

| Clean name | V-Dem variable | Description | Type |
| --- | --- | --- | --- |
| `country` | country_name | Country name | Text |
| `iso3` | country_text_id | Three-letter country code used as the join key | Text |
| `vdem_id` | country_id | V-Dem numeric country ID | Integer |
| `year` | year | Calendar year | Integer |

## Outcome (what we predict)

| Clean name | V-Dem variable | Description | Scale | Higher means | Years | Countries (1990+) |
| --- | --- | --- | --- | --- | --- | --- |
| `media_freedom` | v2x_freexp_altinf | Freedom of Expression and Alternative Sources of Information index. Combines government media censorship, harassment of journalists, media self-censorship, media bias, critical media, range of media perspectives, freedom of discussion (men, women) and academic and cultural freedom. Described in this project as "media freedom and freedom of expression." | 0-1 index | More free | 1789-2025 | 181 |
| `media_freedom_low` | v2x_freexp_altinf_codelow | Lower bound of the uncertainty range for the outcome | 0-1 | | 1789-2025 | 181 |
| `media_freedom_high` | v2x_freexp_altinf_codehigh | Upper bound of the uncertainty range for the outcome | 0-1 | | 1789-2025 | 181 |

The prediction label (decline of 0.05 or more within 3 years) is built from this variable in Phase 3.

## Media context features

Each is a component of the outcome index. Used at the origin year and as past trends (never future values).

| Clean name | V-Dem variable | Question (V-Dem codebook) | Scale | Higher means | Years |
| --- | --- | --- | --- | --- | --- |
| `censorship_freedom` | v2mecenefm | Does the government directly or indirectly attempt to censor the print or broadcast media? | Latent | Less censorship | 1789-2025 |
| `harassment_freedom` | v2meharjrn | Are journalists harassed (threatened, arrested, imprisoned, beaten or killed) for legitimate work? | Latent | Less harassment | 1789-2025 |
| `self_censorship_freedom` | v2meslfcen | Is there self-censorship among journalists on politically sensitive issues? | Latent | Less self-censorship | 1789-2025 |
| `media_fairness` | v2mebias | Is there media bias against opposition parties or candidates? | Latent | Less bias | 1789-2025 |
| `crit_media` | v2mecrit | Are major print and broadcast outlets critical of the government? | Latent | More critical | 1789-2025 |
| `perspective_range` | v2merange | Do major outlets represent a wide range of political perspectives? | Latent | Wider range | 1789-2025 |

## Party-strength features (H1)

V-Dem party-system indices, built by V-Dem from V-Party anti-pluralism scores weighted by seat share.

| Clean name | V-Dem variable | Description | Scale | Higher means | Years | Countries (1990+) |
| --- | --- | --- | --- | --- | --- | --- |
| `party_system_democracy` | v2xpas_democracy | Party-System Democracy Index: commitment to democratic norms across all parties in the lower chamber | 0-1 | **More democratic** (less anti-pluralist) | 1970-2019 | 174 |
| `gov_antiplural` | v2xpas_democracy_government | Governing parties' seat-weighted anti-pluralism | 0-1 | **More anti-pluralist** (see warning) | 1970-2019 | 167 |
| `opp_antiplural` | v2xpas_democracy_opposition | Opposition parties' seat-weighted anti-pluralism | 0-1 | **More anti-pluralist** (see warning) | 1970-2019 | 175 |
| `last_election` | (derived) | Year of the election the party values come from | Year | | 1990-2019 | |
| `years_since_election` | (derived) | Current year minus `last_election` (0 to 5) | Whole number | Older party values | 1990-2019 | |

**Direction warning.** The codebook describes all three as "democracy" indices where higher means more democratic. In the v16 data, the government and opposition columns instead equal the seat-weighted anti-pluralism of those parties (correlation 1.0 with a hand calculation from V-Party), so higher means MORE anti-pluralist. Examples: Hungary 2018 government = 0.895 (Fidesz anti-pluralism 0.906); Germany 2017 government = 0.046. The whole-system index does run as documented (correlation -0.955 with seat-weighted anti-pluralism). In the clean data these two columns are named `gov_antiplural` and `opp_antiplural` to avoid confusion.

**Election years only.** Values exist only in lower-chamber election years (for example, the US has 2010, 2012, 2014, 2016, 2018). `carry_forward_party_system` copies all three scores from the most recent election as a set, for at most 5 years after it and never past 2019. Countries or years with no election in that window stay missing.

**Reliability.** Political pluralism, the most heavily weighted part of the anti-pluralism index, had convergence problems in V-Party because experts disagreed strongly in several countries.

## Disinformation features (H2, strict definition)

| Clean name | V-Dem variable | Question (DSP codebook) | Scale | Higher means | Years | Countries |
| --- | --- | --- | --- | --- | --- | --- |
| `government_integrity` | v2smgovdom | How often do the government and its agents use social media to spread misleading viewpoints or false information to their own population? | Latent | **Less** disinformation | 2000-2025 | 179 |
| `party_integrity` | v2smpardom | How often do major political parties and candidates spread false information to their own population? | Latent | **Less** disinformation | 2000-2025 | 179 |

## Context features (both models)

| Clean name | V-Dem variable | Question | Scale | Higher means | Years | Countries |
| --- | --- | --- | --- | --- | --- | --- |
| `party_speech_integrity` | v2smpolhate | How often do major political parties use hate speech? | Latent | Less hate speech | 2000-2025 | 179 |
| `polarization_low` | v2smpolsoc | How polarized is society on major political issues? | Latent | **Less** polarization | 2000-2025 | 179 |
| `electoral_democracy` | v2x_polyarchy | Electoral Democracy Index | 0-1 index | More democratic | 1789-2025 | 181 |

## Cross-check (not used by the model)

| Variable | Description | Notes |
| --- | --- | --- |
| RSF overall score (INDICATOR = RWB_PFI_OVRL, UNIT_MEASURE = SCORE) | RSF World Press Freedom Index overall score | The same indicator code also holds ranks; filter on UNIT_MEASURE = SCORE. Methodology changed in the 2011-12 edition (labeled "2011-12" in this file) and in 2022, and the score direction changed over time. Verify direction by edition in Phase 2. |

## Considered and excluded

| Variable | Reason |
| --- | --- |
| v2xme_altinf (narrower media index) | Leaves out censorship and journalist harassment; correlation 0.97 with the chosen outcome |
| e_gdppc, e_pop (GDP per capita, population) | End in 2019 in the v16 file |
| v2smgovab, v2smparab (disinformation abroad) | The hypothesis concerns domestic information environments |
| v2smforads, v2smonper | Convergence problems in v16 (DSP cautionary notes) |
| Raw V-Party party-level variables | Replaced by V-Dem's ready-made party-system indices |

## Planned derived variables (defined in Phase 3)

| Name | Definition |
| --- | --- |
| decline_3y | 1 if v2x_freexp_altinf falls by 0.05 or more between year t and year t+3, else 0 |
| decline_3y_strict | Same with a 0.10 threshold (robustness check) |
| Trend features | Change in each feature over the previous 3 years |
