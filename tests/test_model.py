from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.model import (
    apply_filters,
    get_filter_options,
    load_data_quality,
    load_projects,
    load_projects_with_source,
)


def test_load_projects_with_source_reads_canonical_csv(tmp_path: Path) -> None:
    csv_path = tmp_path / "projects_canonical.csv"
    pd.DataFrame(
        {
            "project_id": ["p1", "p2"],
            "project_name": ["Project A", "Project B"],
            "finance_type": ["DF", "FDI"],
            "sector": ["Energy", "Metals"],
            "status": ["operational", None],
            "committed_usd": [100.0, 200.0],
            "year": [2020, 2024],
        }
    ).to_csv(csv_path, index=False)

    projects, source = load_projects_with_source(tmp_path)

    assert source == "csv"
    assert len(projects) == 2
    assert load_projects(tmp_path).equals(projects)


def test_apply_filters_handles_absent_sponsor_type_without_keyerror() -> None:
    projects = pd.DataFrame(
        {
            "project_id": ["p1", "p2"],
            "project_name": ["Project A", "Project B"],
            "finance_type": ["DF", "FDI"],
            "sector": ["Energy", "Metals"],
            "year": [2020, 2024],
        }
    )

    filtered = apply_filters(
        projects,
        {
            "finance_type": ["DF"],
            "sponsor_type": ["state_owned"],
        },
    )

    assert len(filtered) == 1
    assert filtered.iloc[0]["project_id"] == "p1"


def test_get_filter_options_and_load_data_quality_fallbacks(tmp_path: Path) -> None:
    projects = pd.DataFrame(
        {
            "project_id": ["p1"],
            "finance_type": ["DF"],
            "sector": ["Energy"],
            "year": [2021],
        }
    )
    options = get_filter_options(projects)
    assert options["year"] == [2021]
    assert options["finance_type"] == ["DF"]
    assert options["sponsor_type"] == []

    missing_report = load_data_quality(tmp_path)
    assert missing_report["warning_count"] == 1
    assert missing_report["warnings"][0]["warning_type"] == "quality_file_missing"

    (tmp_path / "data_quality.json").write_text("{invalid json", encoding="utf-8")
    invalid_report = load_data_quality(tmp_path)
    assert invalid_report["warnings"][0]["warning_type"] == "invalid_quality_json"

    valid_payload = {"raw_file_count": 3, "row_count": 10, "warning_count": 0, "warnings": []}
    (tmp_path / "data_quality.json").write_text(json.dumps(valid_payload), encoding="utf-8")
    loaded = load_data_quality(tmp_path)
    assert loaded["row_count"] == 10
