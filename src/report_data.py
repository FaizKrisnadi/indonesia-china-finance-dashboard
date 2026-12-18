from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

DEFAULT_REFERENCE_PATH = Path(__file__).resolve().parents[1] / "data" / "reference" / "report_aggregates.json"


@lru_cache(maxsize=4)
def load_report_aggregates(path: Path = DEFAULT_REFERENCE_PATH) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def get_df_report_provinces(path: Path = DEFAULT_REFERENCE_PATH) -> list[dict[str, Any]]:
    return list(load_report_aggregates(path)["df_report_provinces"])


def get_province_coords(path: Path = DEFAULT_REFERENCE_PATH) -> dict[str, tuple[float, float]]:
    raw = load_report_aggregates(path)["province_coords"]
    return {name: (float(coords[0]), float(coords[1])) for name, coords in raw.items()}


def get_fdi_report_regions(path: Path = DEFAULT_REFERENCE_PATH) -> list[dict[str, Any]]:
    return list(load_report_aggregates(path)["fdi_report_regions"])


def get_region_coords(path: Path = DEFAULT_REFERENCE_PATH) -> dict[str, tuple[float, float]]:
    raw = load_report_aggregates(path)["region_coords"]
    return {name: (float(coords[0]), float(coords[1])) for name, coords in raw.items()}
