#!/usr/bin/env python3
"""ChronoSort: group media files into YYYYMM folders based on filename dates.

Usage examples:
    python chronosort.py C:\\Media
    python chronosort.py C:\\Media --dry-run
    python chronosort.py C:\\Media --recursive
    python chronosort.py C:\\Media --copy

The script scans files in the target directory, looks for a date in the
filename, and moves each matching file into a folder named YYYYMM in the same
parent directory. Files that do not contain a recognizable date are left in
place.
"""

from __future__ import annotations

import argparse
import re
import shutil
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Iterator, Optional


MIN_YEAR = 1990
MAX_YEAR = datetime.now().year

YEAR = r"(?:19\d{2}|20\d{2})"
MONTH = r"(?:0[1-9]|1[0-2])"
DAY = r"(?:0[1-9]|[12]\d|3[01])"

# Match common filename date formats like:
#   20260708
#   2026-07-08
#   2026_07_08
#   2026.07.08
#   202607
DATE_PATTERNS = (
    (3, re.compile(rf"(?P<year>{YEAR})[-_. ]?(?P<month>{MONTH})[-_. ]?(?P<day>{DAY})(?!\d)")),
    (3, re.compile(rf"(?P<year>{YEAR})(?P<month>{MONTH})(?P<day>{DAY})(?!\d)")),
    (2, re.compile(rf"(?P<year>{YEAR})[-_. ]?(?P<month>{MONTH})(?!\d)")),
)


@dataclass(frozen=True)
class GroupResult:
    source: Path
    target_folder: Optional[Path]
    action: str


def extract_year_month(filename: str) -> Optional[str]:
    """Return YYYYMM if the filename contains a recognizable date.

    Prefer a full YYYYMMDD match over a weaker YYYYMM match so partial
    substrings do not win when the real date appears later in the filename.
    Only years between MIN_YEAR and MAX_YEAR are accepted.
    """

    candidates: list[tuple[int, int, str]] = []
    for pattern in DATE_PATTERNS:
        specificity, compiled_pattern = pattern
        for match in compiled_pattern.finditer(filename):
            year = int(match.group("year"))
            month = int(match.group("month"))
            day = match.groupdict().get("day")

            if year < MIN_YEAR or year > MAX_YEAR:
                continue

            try:
                if day is not None:
                    datetime(year, month, int(day))
                else:
                    datetime(year, month, 1)
            except ValueError:
                continue

            candidates.append((specificity, match.start(), f"{year:04d}{month:02d}"))

    if not candidates:
        return None

    candidates.sort(key=lambda item: (-item[0], item[1]))
    return candidates[0][2]


def iter_files(directory: Path, recursive: bool) -> Iterator[Path]:
    if recursive:
        yield from (item for item in directory.rglob("*") if item.is_file())
    else:
        yield from (item for item in directory.iterdir() if item.is_file())


def group_file(file_path: Path, group_root: Path, dry_run: bool, copy: bool) -> GroupResult:
    year_month = extract_year_month(file_path.stem)
    if year_month is None:
        return GroupResult(source=file_path, target_folder=None, action="left as-is")

    target_folder = group_root / year_month
    target_folder.mkdir(exist_ok=True)

    destination = target_folder / file_path.name
    if destination.exists():
        return GroupResult(source=file_path, target_folder=target_folder, action="skipped (destination exists)")

    if dry_run:
        return GroupResult(source=file_path, target_folder=target_folder, action="would copy" if copy else "would move")

    if copy:
        shutil.copy2(file_path, destination)
    else:
        shutil.move(str(file_path), str(destination))

    return GroupResult(source=file_path, target_folder=target_folder, action="copied" if copy else "moved")


def group_directory(directory: Path, recursive: bool, dry_run: bool, copy: bool) -> list[GroupResult]:
    if not directory.exists():
        raise FileNotFoundError(f"Directory does not exist: {directory}")
    if not directory.is_dir():
        raise NotADirectoryError(f"Not a directory: {directory}")

    files = sorted(iter_files(directory, recursive), key=lambda path: path.name.lower())
    results: list[GroupResult] = []
    for file_path in files:
        results.append(group_file(file_path, group_root=directory, dry_run=dry_run, copy=copy))
    return results


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Group media files into YYYYMM folders based on dates in filenames."
    )
    parser.add_argument("directory", type=Path, help="Directory containing the media files")
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="Scan files in subdirectories as well",
    )
    parser.add_argument(
        "--copy",
        action="store_true",
        help="Copy files instead of moving them",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Show what would happen without changing files",
    )
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    results = group_directory(
        directory=args.directory,
        recursive=args.recursive,
        dry_run=args.dry_run,
        copy=args.copy,
    )

    folder_counts: Counter[str] = Counter()
    skipped = 0
    for result in results:
        if result.target_folder is None:
            skipped += 1
            continue

        if result.action in {"moved", "copied"}:
            folder_counts[result.target_folder.name] += 1

    for folder_name in sorted(folder_counts):
        print(f"[{folder_name}] {folder_counts[folder_name]} file(s)")

    print(
        f"Processed {len(results)} file(s); grouped {sum(folder_counts.values())} file(s) into {len(folder_counts)} folder(s); skipped {skipped} file(s)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())