"""Utilities for reading/searching text files efficiently in tests."""

from collections import deque
from pathlib import Path


def read_last_lines(path: Path, *, max_lines: int = 50, encoding: str = "utf-8") -> list[str]:
    """Read the last N lines from a text file.

    This implementation streams the file and keeps only the last N lines in memory.
    """
    if max_lines <= 0:
        return []

    buffer: deque[str] = deque(maxlen=max_lines)
    with path.open("r", encoding=encoding, errors="replace") as handle:
        for line in handle:
            buffer.append(line.rstrip("\n"))
    return list(buffer)


def find_line_containing(
    path: Path,
    *,
    required_substrings: list[str],
    tail_lines: int = 50,
    encoding: str = "utf-8",
) -> str | None:
    """Find the first line containing all required substrings.

    Searches the tail of the file first (most common for audit exports), then falls back to a full scan.
    """
    required = [s for s in required_substrings if s]
    if not required:
        return None

    tail = read_last_lines(path, max_lines=tail_lines, encoding=encoding)
    for line in reversed(tail):
        if all(substr in line for substr in required):
            return line

    with path.open("r", encoding=encoding, errors="replace") as handle:
        for line in handle:
            candidate = line.rstrip("\n")
            if all(substr in candidate for substr in required):
                return candidate

    return None
