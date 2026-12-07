# Raw data

Raw files are not stored in git. Download them from the sources below and place them in this folder unchanged.

| File | Source | Version | License |
| --- | --- | --- | --- |
| V-Dem-CY-FullOthers-v16_csv.zip | https://v-dem.net/data/the-v-dem-dataset/ | v16 (March 2026) | CC BY-SA 4.0 (stated on the V-Dem download page) |
| codebook_v16.pdf | https://www.v-dem.net/data/reference-documents/ | v16 | Reference document |
| CPD_V-Party_CSV_v2.zip | https://www.v-dem.net/data/v-party-dataset/ | v2 (2022) | No license stated; cite as the V-Party codebook asks (DOI 10.23696/vpartydsv2). Reference only. |
| DigitalSocietyProject-v8-CSV.zip | https://digitalsocietyproject.org/ | v8 (March 2026) | No license stated; free download, citation requested. Reference only (the same variables are in the V-Dem file). |
| ert.csv, ERT_codebook_v16.pdf | https://v-dem.net/data/ (ERT dataset) | v16 | No license stated. Not used in the current design. |
| RWB_PFI.csv, RWB_PFI_WIDEF.csv | World Bank Data360 (RSF World Press Freedom Index) | 2002-2025 | World Bank datasets default to CC BY 4.0, but third-party data may carry the provider's terms; RSF publishes no explicit license. Cross-check only, not redistributed. |
| 2026.csv | https://rsf.org/en/index | 2026 edition | No explicit license found. Cross-check only, not redistributed. |

## License notes (checked December 2, 2026)

- Every variable the model uses comes from the V-Dem v16 file, which is licensed CC BY-SA 4.0. That requires attribution, and anything derived from it that is shared (such as data_clean/) must use the same license.
- V-Party, Digital Society, ERT and RSF state no explicit license on their download pages. These files are not redistributed in this repository; they are cited in the documentation.
- The project's own code can carry a separate software license.
