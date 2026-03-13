"""CSV helpers for UI and API test assertions."""

import csv
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CsvTable:
    header: list[str]
    rows: list[dict[str, str]]


def read_csv_table(path: Path, *, encoding: str = "utf-8") -> CsvTable:
    """Read a CSV file into header + dict rows."""
    with path.open("r", encoding=encoding, newline="") as handle:
        reader = csv.DictReader(handle)
        header = list(reader.fieldnames or [])
        rows: list[dict[str, str]] = []
        for row in reader:
            # csv module returns dict[str, str | None]; normalize to str
            normalized: dict[str, str] = {key: (value or "").strip() for key, value in row.items() if key}
            rows.append(normalized)
    return CsvTable(header=header, rows=rows)


def normalize_bool(value: str) -> str:
    """Normalize common boolean representations to 'true'/'false'."""
    candidate = value.strip().lower()
    if candidate in {"true", "t", "1", "yes", "y"}:
        return "true"
    if candidate in {"false", "f", "0", "no", "n"}:
        return "false"
    return candidate


def normalize_decimal_str(value: str, *, places: int = 2) -> str:
    """Normalize a decimal string to a fixed number of places when possible."""
    candidate = value.strip()
    if candidate == "":
        return candidate
    try:
        quant = Decimal(1).scaleb(-places)  # 10^-places
        return str(Decimal(candidate).quantize(quant))
    except InvalidOperation, ValueError:
        return candidate


def index_rows_by_key(rows: list[dict[str, str]], *, key: str) -> dict[str, dict[str, str]]:
    """Create a mapping of key value -> row dict."""
    indexed: dict[str, dict[str, str]] = {}
    for row in rows:
        if key not in row:
            continue
        indexed[row[key]] = row
    return indexed


def project_row(row: dict[str, Any], keys: list[str]) -> dict[str, str]:
    """Project and stringify a row to a subset of keys."""
    return {key: str(row.get(key, "")).strip() for key in keys}
