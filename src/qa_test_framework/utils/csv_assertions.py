"""CSV assertions shared across UI tests."""

from pathlib import Path

from qa_test_framework.utils.csv_utils import (
    index_rows_by_key,
    normalize_bool,
    normalize_decimal_str,
    read_csv_table,
)


def expected_ids_where_age_gt(source_csv: Path, *, threshold: int = 30) -> list[str]:
    """Return dataset Ids where Age > threshold."""
    source = read_csv_table(source_csv)
    expected_ids = [row["Id"] for row in source.rows if int(row.get("Age", "0")) > threshold]
    assert expected_ids, f"Expected source dataset to include rows with Age > {threshold}"
    return expected_ids


def assert_export_matches_source(
    *,
    exported_csv: Path,
    source_csv: Path,
    expected_ids: list[str],
) -> None:
    """Assert exported CSV matches source rows for the given Ids."""
    exported = read_csv_table(exported_csv)
    source = read_csv_table(source_csv)

    assert exported.header == source.header, f"Unexpected header: {exported.header}"

    exported_by_id = index_rows_by_key(exported.rows, key="Id")
    source_by_id = index_rows_by_key(source.rows, key="Id")

    for expected_id in expected_ids:
        assert expected_id in exported_by_id, f"Expected exported results to contain row with Id={expected_id}"

        expected_source_row = source_by_id[expected_id]
        exported_row = exported_by_id[expected_id]

        for key in ["FirstName", "LastName", "Email", "Phone", "Country", "SignupDate"]:
            assert exported_row.get(key) == expected_source_row.get(key), (
                f"Mismatch for Id={expected_id} column={key}: "
                f"expected={expected_source_row.get(key)!r} actual={exported_row.get(key)!r}"
            )
        assert int(exported_row.get("Age", "0")) == int(expected_source_row.get("Age", "0"))
        assert normalize_decimal_str(exported_row.get("Balance", "")) == normalize_decimal_str(
            expected_source_row.get("Balance", ""),
        )
        assert normalize_bool(exported_row.get("IsActive", "")) == normalize_bool(
            expected_source_row.get("IsActive", ""),
        )
