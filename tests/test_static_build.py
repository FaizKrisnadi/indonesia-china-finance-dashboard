from __future__ import annotations

from pathlib import Path

import pandas as pd

from scripts.build_static_data import build_static_data_js
from src.report_data import (
    get_df_report_provinces,
    get_fdi_report_regions,
    get_province_coords,
    get_region_coords,
)


def test_canonical_report_aggregates_integrity() -> None:
    provinces = get_df_report_provinces()
    province_coords = get_province_coords()
    fdi_regions = get_fdi_report_regions()
    region_coords = get_region_coords()

    assert len(provinces) == 38
    province_names = {row["province_name"] for row in provinces}
    assert "Jakarta Special Capital Region" in province_names
    assert "West Papua" in province_names
    assert all(name in province_coords for name in province_names)

    bali = next(row for row in provinces if row["province_name"] == "Bali")
    assert bali["region"] == "Nusa Tenggara"
    assert bali["project_value_2024_usd_b"] == 0.6

    for lat, lon in province_coords.values():
        assert -12.0 <= lat <= 7.0
        assert 94.0 <= lon <= 142.0

    assert len(fdi_regions) == 8
    region_names = {row["region"] for row in fdi_regions}
    assert "Not Specified" in region_names
    for name in region_names - {"Not Specified"}:
        assert name in region_coords


def test_build_static_data_js_generates_expected_bundle(tmp_path: Path) -> None:
    processed_dir = tmp_path / "processed"
    processed_dir.mkdir()
    pd.DataFrame(
        {
            "project_id": ["df_1", "fdi_1"],
            "project_name": ["Grid Loan", "Nickel Plant"],
            "finance_type": ["DF", "FDI"],
            "sector": ["ENERGY", "Metals"],
            "status": ["operational", None],
            "committed_usd": [100_000_000.0, 250_000_000.0],
            "disbursed_usd": [None, None],
            "year": [2021, 2024],
        }
    ).to_csv(processed_dir / "projects_canonical.csv", index=False)

    out_path = tmp_path / "data.js"
    written = build_static_data_js(processed_dir=processed_dir, output_path=out_path)
    content = written.read_text(encoding="utf-8")

    assert "const PROJECTS =" in content
    assert "const DF_REPORT_PROVINCES =" in content
    assert "const FDI_REPORT_REGIONS =" in content
    assert "const PROVINCE_COORDS =" in content
    assert "const REGION_COORDS =" in content
    assert "Jakarta Special Capital Region" in content
    assert "Not Specified" in content
    assert '"disbursed_usd": null' in content
