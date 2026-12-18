# Data Dictionary

## Canonical Project Table

| Field | Type | Description |
|---|---|---|
| `project_id` | string | Source project identifier. |
| `project_name` | string | Project name/title. |
| `finance_type` | string | Finance class (`DF` for Development Finance, `FDI` for Foreign Direct Investment). |
| `sector` | string | Project sector classification. |
| `province` | string | Indonesian province where the project is located (null when absent in primary source). |
| `district` | string | District/city/municipality (null when absent in primary source). |
| `latitude` | float | Latitude coordinate in decimal degrees (`[-90, 90]`; out-of-range values are rejected as null). |
| `longitude` | float | Longitude coordinate in decimal degrees (`[-180, 180]`; out-of-range values are rejected as null). |
| `status` | string | Canonical delivery status (`operational`, `implementation`, `approved`, `pledged`, `delayed`, `stalled`, `cancelled`). |
| `approval_date` | datetime | Date of project approval/commitment. |
| `construction_start_date` | datetime | Construction or implementation start date. |
| `financial_close_date` | datetime | Date of financial close or loan signing. |
| `operation_date` | datetime | Commercial operation or completion date. |
| `committed_usd` | float | Total committed capital in nominal USD. |
| `disbursed_usd` | float | Total disbursed capital in nominal USD (null when source does not report disbursements). |
| `year` | integer | Commitment or transaction year reported by source. |

## Quality Output (`data/processed/data_quality.json`)

| Key | Type | Description |
|---|---|---|
| `generated_at_utc` | string | ETL execution timestamp (UTC ISO-8601). |
| `raw_file_count` | integer | Number of files discovered in `data/raw`. |
| `row_count` | integer | Number of output rows in canonical dataset. |
| `warning_count` | integer | Number of ETL warnings recorded. |
| `warnings` | list[object] | Warning records with source file, type, and message. |
| `missing_pct` | object | Percent missing by canonical field. |
