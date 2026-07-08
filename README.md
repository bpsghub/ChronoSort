# ChronoSort

Automatically group media files into month-based folders from filename dates.

## How it works

- Scans a directory for media files.
- Looks for date-like patterns in each filename, such as `20260708`, `2026-07-08`, or `202607`.
- Moves each matching file into a folder named after the year and month, such as `202607`.
- Leaves files without a recognizable date unchanged.
- Prints a summary of how many files were grouped into each folder.

## Usage

```bash
python chronosort.py C:\Path\To\Media
```

Optional flags:

```bash
python chronosort.py C:\Path\To\Media --dry-run
python chronosort.py C:\Path\To\Media --recursive
python chronosort.py C:\Path\To\Media --copy
```

## Notes

- By default, files are moved, not copied.
- ChronoSort does not modify files that do not contain a recognizable date.
- If a destination filename already exists, the file is skipped.
