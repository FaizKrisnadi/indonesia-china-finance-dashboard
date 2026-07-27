# Data Sources and Attribution

This dashboard distinguishes project-level sources that generate canonical dashboard rows from
contextual datasets used for validation and comparison. Public availability does not transfer
ownership of the source data, and each provider retains rights in its respective dataset.

## Active project-level sources

### Development finance

- **AidData.** *Global Chinese Development Finance Dataset, Version 3.0* (GCDF 3.0).
  The dashboard filters the public dataset to Indonesia and maps the resulting records to the
  canonical development-finance schema.
- Official dataset page:
  <https://www.aiddata.org/data/aiddatas-global-chinese-development-finance-dataset-version-3-0>
- License: Open Data Commons Attribution License (ODC-By) 1.0.
  Public use requires attribution to AidData and preservation of the applicable license notice.

### Foreign direct investment

- **American Enterprise Institute and The Heritage Foundation.** *China Global Investment
  Tracker* (CGIT).
- The canonical FDI project rows are generated from the Indonesia investment extract in
  `cgit_indonesia_investments_2006_2025.xlsx`.
- Tracker page: <https://www.aei.org/china-global-investment-tracker/>

## Contextual and validation sources

The following files are retained as aggregate reference series. They do not add project-level rows
to the canonical dataset and do not affect project counts, project-level committed values, or
project rankings:

- **BPS-Statistics Indonesia and Indonesia's Ministry of Investment/BKPM:** annual investment
  realization by investor country, including China, for 2015-2023
  (`bps_fdi_china_2015_2023.xlsx`).
- **BPS-Statistics Indonesia and Indonesia's Ministry of Investment/BKPM:** country-level
  investment-realization series for 2000-2024 (`bps_fdi_country_2000_2024_combined.xlsx`).
- **Bank Indonesia:** aggregate FDI in Indonesia by country of origin
  (`BI_FDI In Indonesia By Country Of Origin.xls`).
- **International Monetary Fund:** Direct Investment Positions data (`IMF DIP.csv`).

These aggregate series use concepts that may differ from CGIT's project-level commitments.
They should not be combined without clearly distinguishing announced commitments, realized
investment, flows, and positions.

## World Bank status

No World Bank dataset or indicator is currently mapped into the ETL pipeline. The World Bank
should be listed as an active source only after a specific indicator, edition, retrieval date, and
analytical role have been documented and integrated.

## Independence statement

The Indonesia-China Finance Dashboard is an independently developed data-integration and
visualization project by Muhammad Faiz Krisnadi. Source institutions retain rights in their
respective datasets and do not necessarily endorse the dashboard or its analysis.
