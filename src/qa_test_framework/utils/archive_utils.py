"""Utilities for working with archive files."""

from pathlib import Path
from zipfile import ZipFile


def extract_zip(zip_path: Path, extract_to: Path) -> list[Path]:
    """Extract a zip file to a target directory.

    Args:
        zip_path: Path to the zip archive.
        extract_to: Directory where contents should be extracted.

    Returns:
        List of extracted file paths (relative paths resolved under extract_to).
    """
    extract_to.mkdir(parents=True, exist_ok=True)
    extracted_paths: list[Path] = []

    with ZipFile(zip_path) as zip_file:
        zip_file.extractall(path=extract_to)
        for name in zip_file.namelist():
            # Keep directories out of the returned list
            if name.endswith("/"):
                continue
            extracted_paths.append(extract_to / name)

    return extracted_paths
