from __future__ import annotations

from pathlib import Path

import openpyxl
import pandas as pd
import pytest

from src.etl import (
    CGIT_INDONESIA_FILENAME,
    CGIT_TRACKER_FILENAME,
    LATITUDE_CANDIDATES,
    LONGITUDE_CANDIDATES,
    ETLWarning,
    _finalize_schema,
    _find_column,
    _generate_deterministic_ids,
    _standardize_aiddata,
    normalize_status,
    read_raw_file,
    run_etl,
)


def test_find_column_uses_exact_normalized_match_only() -> None:
    aiddata_like = pd.DataFrame(
        {
            "Amount (Nominal USD)": [100.0],
            "Year": [2021],
            "Region": ["East Asia"],
        }
    )

    assert _find_column(aiddata_like, ["Disbursed Amount (Nominal USD)"]) is None
    assert _find_column(aiddata_like, LATITUDE_CANDIDATES) is None
    assert _find_column(aiddata_like, LONGITUDE_CANDIDATES) is None
    assert _find_column(aiddata_like, ["Amount (Nominal USD)"]) == "Amount (Nominal USD)"
    assert _find_column(aiddata_like, ["year"]) == "Year"


def test_standardize_aiddata_preserves_null_disbursed_and_canonical_status() -> None:
    raw = pd.DataFrame(
        {
            "AidData Record ID": ["1001", "1002", "1003", "1004"],
            "Recipient": ["Indonesia", "Indonesia", "Indonesia", "Brazil"],
            "Title": ["Dam Pledge", "Grid Upgrade", "Rail Project", "Other Country"],
            "Sector Name": ["ENERGY", "ENERGY", "TRANSPORT", "ENERGY"],
            "Status": ["Pipeline: Pledge", "Suspended", "Completion", "Completion"],
            "Commitment Year": [2019, 2020, 2021, 2021],
            "Commitment Date (MM/DD/YYYY)": ["01/15/2019", "06/01/2020", "03/10/2021", "01/01/2021"],
            "Actual Implementation Start Date (MM/DD/YYYY)": [None, "08/01/2020", "05/01/2021", None],
            "Actual Completion Date (MM/DD/YYYY)": [None, None, "11/30/2022", None],
            "Amount (Nominal USD)": [300_000_000.0, 150_000_000.0, 50_000_000.0, 999.0],
        }
    )
    warnings: list[ETLWarning] = []
    audits = []

    standardized, rows_in, rows_excluded = _standardize_aiddata(raw, "aiddata.xlsx", warnings, audits)

    assert rows_in == 4
    assert rows_excluded == 1
    assert len(standardized) == 3
    assert standardized["disbursed_usd"].isna().all()
    assert standardized["committed_usd"].tolist() == [300_000_000.0, 150_000_000.0, 50_000_000.0]
    assert standardized["status"].tolist() == ["pledged", "stalled", "operational"]
    assert standardized["approval_date"].notna().all()
    assert int(standardized["construction_start_date"].notna().sum()) == 2
    assert int(standardized["operation_date"].notna().sum()) == 1


def test_finalize_schema_enforces_geographic_bounds() -> None:
    frame = pd.DataFrame(
        {
            "project_id": ["p1", "p2", "p3"],
            "project_name": ["Valid", "Bad Lat", "Bad Lon"],
            "finance_type": ["FDI", "FDI", "FDI"],
            "latitude": [-6.2, 2021.0, -7.0],
            "longitude": [106.8, 110.0, 195.0],
            "status": ["Suspended", "Completion", None],
            "year": [2021, 2021, 2022],
        }
    )
    warnings: list[ETLWarning] = []

    cleaned = _finalize_schema(frame, "test.xlsx", warnings)

    assert cleaned.loc[0, "latitude"] == pytest.approx(-6.2)
    assert cleaned.loc[0, "longitude"] == pytest.approx(106.8)
    assert pd.isna(cleaned.loc[1, "latitude"])
    assert pd.isna(cleaned.loc[2, "longitude"])
    assert cleaned.loc[0, "status"] == "stalled"
    assert cleaned.loc[1, "status"] == "operational"
    assert any(item.warning_type == "invalid_coordinates" for item in warnings)


def test_read_raw_file_triggers_header_scanner_on_banner_rows(tmp_path: Path) -> None:
    workbook = openpyxl.Workbook()
    sheet = workbook.active
    sheet.title = "Dataset 1"
    sheet.append([None, "China Global Investment Tracker"])
    sheet.append([None, "Copyright Notice"])
    sheet.append([])
    sheet.append([None, "Dataset 1 Investments"])
    sheet.append([])
    sheet.append([None, "Year", "Month", "Investor", "Quantity in Millions", "Sector", "Country"])
    sheet.append([1, 2023, "June", "Tsingshan", 500, "Metals", "Indonesia"])
    sheet.append([2, 2024, "April", "BYD", 760, "Transport", "Indonesia"])
    xlsx_path = tmp_path / "banner_cgit.xlsx"
    workbook.save(xlsx_path)

    warnings: list[ETLWarning] = []
    frame, parser = read_raw_file(xlsx_path, warnings)

    assert "excel_fallback_scan" in parser
    assert len(frame) == 2
    assert "Country" in frame.columns
    assert "Investor" in frame.columns


def test_deterministic_ids_preserve_same_investor_same_year_deals() -> None:
    frame = pd.DataFrame(
        {
            "project_id": [pd.NA, pd.NA, pd.NA, pd.NA],
            "project_name": ["Alibaba", "Alibaba", "Tsingshan", "Tsingshan"],
            "finance_type": ["FDI", "FDI", "FDI", "FDI"],
            "sector": ["Other", "Other", "Metals", "Metals"],
            "committed_usd": [300_000_000.0, 100_000_000.0, 200_000_000.0, 200_000_000.0],
            "year": [2022, 2022, 2023, 2023],
        }
    )
    countries = pd.Series(["Indonesia"] * 4)

    result = _generate_deterministic_ids(frame, "cgit.xlsx", countries, id_namespace="cgit")

    assert result["project_id"].nunique() == 4
    assert all(str(pid).startswith("gen_") for pid in result["project_id"])


def test_run_etl_deduplicates_cgit_overlap_and_flags_zero_rows(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    out_dir = tmp_path / "out"
    raw_dir.mkdir()

    # Build CGIT tracker with banner rows on Dataset 1 (header row 5)
    wb_tracker = openpyxl.Workbook()
    ws_tracker = wb_tracker.active
    ws_tracker.title = "Dataset 1"
    for _ in range(5):
        ws_tracker.append([None, "Banner"])
    ws_tracker.append([None, "Year", "Month", "Investor", "Quantity in Millions", "Sector", "Country", "Region"])
    ws_tracker.append([1, 2022, "August", "Alibaba", 300, "Other", "Indonesia", "East Asia"])
    ws_tracker.append([2, 2022, "July", "Alibaba", 100, "Other", "Indonesia", "East Asia"])
    wb_tracker.save(raw_dir / CGIT_TRACKER_FILENAME)

    # Build CGIT Indonesia extract containing the same 2 deals + 1 new 2025 deal
    wb_idn = openpyxl.Workbook()
    ws_idn = wb_idn.active
    ws_idn.append(["Year", "Month", "Investor or Builder", "Sector", "Country", "Amount", "Type", "Amount_musd"])
    ws_idn.append([2022, "August", "Alibaba", "Other", "Indonesia", "300M", "Investment", 300])
    ws_idn.append([2022, "July", "Alibaba", "Other", "Indonesia", "100M", "Investment", 100])
    ws_idn.append([2025, "January", "BYD", "Transport", "Indonesia", "760M", "Investment", 760])
    wb_idn.save(raw_dir / CGIT_INDONESIA_FILENAME)

    projects, report = run_etl(raw_dir=raw_dir, out_dir=out_dir, strict=True, methodology_path=None)

    assert len(projects) == 3
    assert projects["latitude"].isna().all()
    assert projects["longitude"].isna().all()
    assert projects["province"].isna().all()
    assert report["row_count"] == 3

    # Now verify strict mode fails loudly when a present primary source yields 0 Indonesia rows
    wb_empty = openpyxl.Workbook()
    ws_empty = wb_empty.active
    ws_empty.append(["Year", "Month", "Investor or Builder", "Sector", "Country", "Amount", "Type", "Amount_musd"])
    ws_empty.append([2024, "June", "Demo", "Energy", "Brazil", "100M", "Investment", 100])
    wb_empty.save(raw_dir / CGIT_INDONESIA_FILENAME)

    with pytest.raises(ValueError, match="loaded 0 Indonesia rows"):
        run_etl(raw_dir=raw_dir, out_dir=out_dir, strict=True, methodology_path=None)

    _, non_strict_report = run_etl(raw_dir=raw_dir, out_dir=out_dir, strict=False, methodology_path=None)
    assert any(w["warning_type"] == "primary_source_zero_rows" for w in non_strict_report["warnings"])


def test_normalize_status_canonical_mapping() -> None:
    assert normalize_status("Completion") == "operational"
    assert normalize_status("Suspended") == "stalled"
    assert normalize_status("Pipeline: Commitment") == "approved"
    assert normalize_status("Pipeline: Pledge") == "pledged"
    assert normalize_status("Implementation") == "implementation"
    assert pd.isna(normalize_status(""))


def test_processed_canonical_csv_invariants() -> None:
    csv_path = Path("data/processed/projects_canonical.csv")
    if not csv_path.exists():
        pytest.skip("Processed canonical CSV not present")

    projects = pd.read_csv(csv_path)
    df_rows = projects[projects["finance_type"] == "DF"]
    fdi_rows = projects[projects["finance_type"] == "FDI"]

    assert len(df_rows) == 437
    assert len(fdi_rows) == 94
    assert len(projects) == 531
    assert df_rows["disbursed_usd"].isna().all()
    assert projects["latitude"].dropna().between(-90.0, 90.0).all()
    assert projects["longitude"].dropna().between(-180.0, 180.0).all()
    assert projects["project_id"].nunique() == len(projects)
