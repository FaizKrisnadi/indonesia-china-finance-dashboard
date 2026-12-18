# Indonesia-China Finance Dashboard

Portfolio-grade Streamlit dashboard for Chinese FDI and development finance projects in Indonesia.

[![Live Dashboard](https://img.shields.io/badge/Live%20Dashboard-investment.faizkrisnadi.com-0A7B83?style=for-the-badge)](https://investment.faizkrisnadi.com/)

Open the deployed app at [investment.faizkrisnadi.com](https://investment.faizkrisnadi.com/).

<p>
  <a href="https://investment.faizkrisnadi.com/">
    <img src="docs/assets/dashboard-preview.png" alt="Preview of the Indonesia-China Finance Dashboard" width="900">
  </a>
</p>

## Stack
- Python 3.11
- Streamlit (multi-page primary app in `app/Home.py`)
- pandas + openpyxl
- Plotly + PyDeck
- Static HTML/JS dashboard (`index.html`, `app.js`, generated `data.js`)
- pytest + Node built-in test runner
- ruff + pre-commit + GitHub Actions CI

## Project Layout
- `app/Home.py` (Streamlit entrypoint)
- `app/nav_pages/` (modular page entrypoints + `ui_components.py`, `home_view.py`, `df_views.py`, `fdi_views.py`, `common.py` facade)
- `app/sections.py`, `app/shared.py`, `app/theme.py`
- `src/etl.py`, `src/model.py`, `src/metrics.py`, `src/report_data.py`
- `data/reference/report_aggregates.json` (canonical AidData June 2025 provincial DF and regional FDI aggregates)
- `scripts/build_static_data.py` (reproducible generator for `data.js`)
- `index.html`, `app.js`, `data.js`, `styles.css` (static dashboard build)
- `tests/` (`test_etl.py`, `test_model.py`, `test_metrics.py`, `test_static_build.py`, `test_app_js.mjs`)
- `docs/data_dictionary.md`, `docs/methodology.md`

## Quickstart
```bash
make setup
make etl
make static-data
make run
```

## Testing
```bash
make test
make test-js
```

## Linting
```bash
make lint
```

## Data Workflow
1. Put raw source files in `data/raw` (`.csv`, `.xlsx`, `.xls`).
2. Run `make etl` (`python3 -m src.etl --strict`).
3. ETL writes:
   - `data/processed/projects_canonical.csv`
   - `data/processed/data_quality.json`
   - `docs/methodology.md`
4. Run `make static-data` to regenerate `data.js` from `data/processed/projects_canonical.csv`, `data/processed/data_quality.json`, and `data/reference/report_aggregates.json`.

## Canonical Fields
ETL standardizes all sources into:
`project_id, project_name, finance_type, sector, province, district, latitude, longitude, status, approval_date, construction_start_date, financial_close_date, operation_date, committed_usd, disbursed_usd, year`

## Dashboard Features
- Global filters on every page: year, finance type, sector, status
- Overview KPIs + trend charts (nominal USD for project-level records; constant 2024 USD clearly labeled on report aggregate tables)
- Spatial explorer using verified coordinates or cited regional/provincial report aggregates
- Finance & Delivery funnel + cohorts + delay diagnostics
- Impact & Friction comparison of high vs low exposure regions
- Data quality & metadata expander with ETL warnings, source load audit, and missingness diagnostics

## Notes
- ETL never fabricates unavailable source fields; missing values (such as AidData GCDF v3.0 disbursements and CGIT coordinates) remain null and are surfaced in quality diagnostics.
- Full mapping assumptions and metric definitions are documented in `docs/methodology.md`.
