# Technical design and uv setup

[Documentation home](README.md) | [Data contracts](data-sources.md) |
[Maintenance](maintenance.md)

## Source inventory

All Python files under `src`:

| File | Responsibilities |
| --- | --- |
| `calendar_maker\__init__.py` | Exports `main()`, which returns `run_calendar_maker()`'s status for the installed console-script wrapper |
| `calendar_maker\__main__.py` | Absolute-import launcher for `python -m calendar_maker` and PyInstaller native executables |
| `calendar_maker\gen_calendar.py` | CLI parsing, logging, cached data assembly, SVG drawing, browser discovery, PDF printing, year generation, error reporting |
| `calendar_maker\utils\holiday_api_pull.py` | HK raw/bilingual feeds and England/Wales bank-holiday adapter |
| `calendar_maker\utils\chinese_calendar.py` | cnlunar adapter, selected traditional festivals, Traditional Chinese conversion, solar-term list |
| `calendar_maker\utils\starred_days.py` | Recurring-date validation, JSON loading/saving, starred-date membership |

Non-Python data: `calendar_maker\data\starred_days.json` is the bundled default
template. A working-directory override or explicit external JSON holds user edits.
Tests are in `tests\test_starred_days.py`. Detailed comments in the original
holiday/lunar modules include historical raw-library examples; the actual
normalised return dictionaries in [data contracts](data-sources.md) are the
current interface, not those long historical samples.

## Execution flow

```text
calendar-maker console script
  -> calendar_maker.main()
    -> run_calendar_maker(argv)
      -> build_parser / parse_year
      -> setup_logging
      -> load_starred_days
      -> list/add/remove and return, OR:
      -> CalendarSource(config)
      -> generate_year for each unique requested year
        -> create_svg_calendar for months 1..12
          -> CalendarSource.month / _build_month
            -> get_chinese_calendar_day for each civil date
            -> cached CalendarSource.holidays for each year
            -> Gregorian OR lunar star membership
          -> draw main cells, mini-calendars, solar terms
        -> write_pdf using a discovered browser
```

No explicit years means the current local-clock year. Explicit management
operations are rejected if years are present. They do not build `CalendarSource`,
fetch feeds, or discover a browser. Parsed options pass a configuration snapshot
to `CalendarSource`; files are not reread for each calendar cell.

## CLI and logging

`parse_year` raises `argparse.ArgumentTypeError` for nonintegers or values outside
1900-2100. `build_parser` defines all options and the mutually exclusive
management actions; see [usage](usage.md) for the public contract.

`setup_logging` creates the log directory, a timestamped UTF-8 file handler at
DEBUG level, and a console handler at INFO. It calls `logging.basicConfig`;
embedding the tool in a process with existing logging handlers can change how
configuration takes effect. Timestamp resolution is seconds; do not assume
simultaneous runs get uniquely named logs.

Configuration validation/read/write errors are logged and return 1. Generation
catches `requests.RequestException` and `RuntimeError`, logs them, and returns 1.
Provider-schema exceptions, some filesystem errors, and dependency exceptions
can propagate as tracebacks. The installed command now preserves the returned
status through its console wrapper. Success returns 0; argparse usage failures
exit with 2.

## Data assembly and caching

`CalendarSource` owns:

- `_starred_days`: a `dict[str, set[tuple[int, int]]]`, loaded once or injected.
- `_holidays`: per-year dictionaries with `hk` and `uk` mappings.
- `_months`: `(year, month)` to a list of day dictionaries.

`holidays(year)` calls both adapters once per year per process; it does not save
a disk cache or reuse downloads in another invocation. Each adapter downloads
its whole feed again for a new year. The combined cache is assigned only after
both calls succeed.

`_build_month` uses `calendar.monthrange` to create one record per civil date:

```python
{
    'date': date(2026, 2, 27),
    'day': 27,
    'lunar': {...},            # daily lunar-adapter contract
    'starred': True,           # Gregorian OR lunar configuration match
    'holidays': [('name', 'hk'), ('name', 'uk'), ('name', 'cn')],
    'red': False               # Sunday OR England/Wales holiday
}
```

HK holidays are appended first, then England/Wales, then traditional lunar
festivals. The date above is an illustrative record, not a full holiday
prediction. `month` memoises records; modifying configuration after a month is
built will not invalidate the cache. Construct a new source for a new snapshot.

`adjacent_month` uses a numeric month index to cross year boundaries.
`grid_position` shifts Python's Monday-based weekday numbering into Sunday-first
row/column positions. Full-year generation also needs December of the preceding
year and January of the following year for mini-calendars.

## SVG rendering

Rendering is handwritten SVG strings rather than an HTML template or plotting
library. `svg_text` escapes text content with `xml.sax.saxutils.escape`. Text
comes from adapters and fixed layout settings; do not introduce unescaped
user-controlled SVG attributes when extending the design.

Core dimensions/constants in `gen_calendar.py`:

- Canvas: 1520 x 1070 pixels; margin: 20 pixels.
- Header: 60 pixels; weekday header: 40 pixels.
- Seven columns and six reserved week rows.
- Font family: `Arial Unicode MS`; date-number family: `Arial Black`.
- Fixed lunar, Gan-Zhi, zodiac, holiday, and Yi/Ji font sizes and spacing.
- White gradients/glow improve legibility among side annotations.

Drawing helpers:

| Helper | Behavior |
| --- | --- |
| `unique` | Removes duplicates while preserving order |
| `dedupe_holidays` | Keeps a name only when similarity to every previously kept name is at most 0.6; does not include region in comparison |
| `lunar_display` | Solar term first; month name on lunar day 1; otherwise day name |
| `draw_yiji` | Draws recommended/avoided lists at opposite sides, truncating overflow |
| `draw_day` | Draws date, optional star, lunar/Gan-Zhi/zodiac text and holiday labels; state suppresses repeated Gan-Zhi-year and zodiac text |
| `draw_mini_calendar` | Draws a compact neighboring month with Sunday/bank-holiday coloring, but no stars |
| `draw_solar_terms` | Draws the sorted annual term list in four columns |
| `create_svg_calendar` | Writes one complete UTF-8 SVG, including day-cell borders and supplementary panels |

The supplement panels occupy fixed positions in the last reserved row. Fonts,
long labels, or crowded six-row months can affect layout; inspect representative
months before making distribution claims. Font installation and visual testing
are separate from mathematical date correctness.

## PDF generation

`generate_year` creates `OUTPUT_DIR\YEAR_zh`, writes the twelve SVGs, then calls
`write_pdf` for `YEAR_zh.pdf`. Repeated output filenames are overwritten; no
rollback or incremental skip is implemented.

`find_chrome` searches recognized executable names on PATH, then four standard
Chrome/Edge Windows paths. `write_pdf`:

1. Requires a discovered browser.
2. Creates a temporary HTML file containing absolute `file:` URLs to the SVGs.
3. Applies zero-margin CSS with the SVG page dimensions and a page break between
   images, except after the last image.
4. Runs one browser process with a separate temporary user-data profile.
5. Removes the temporary HTML/profile after the subprocess finishes.
6. Checks the return code and PDF-file existence.

The subprocess receives a list of arguments, not a shell command, with:

| Browser argument | Purpose |
| --- | --- |
| `--headless=new` | Render/print without a visible browser window |
| `--disable-gpu` | Disable GPU acceleration for this invocation |
| `--no-first-run` | Avoid first-run browser setup |
| `--no-pdf-header-footer` | Omit automatic URL/date headers and footers |
| `--user-data-dir=...` | Use an isolated temporary profile |
| `--print-to-pdf=...` | Choose the absolute output PDF path |
| Final `file:` URL | Open the temporary local HTML document |

The browser subprocess timeout is 600 seconds. Captured stderr is reported for
a nonzero exit or missing file; timeout raises a runtime error. Existence alone
does not prove a correct/new PDF if an older file remains: validate page count,
content, and timestamps in a fresh output directory.
No `html2image` call is used in this path.

## Starred-day data and persistence

`parse_starred_date(calendar, value)` returns `(month, day)`:

- Gregorian validation uses `date(2000, month, day)` to allow February 29.
- Lunar validation allows months 1-12 and days 1-30.
- Invalid calendars/formats/ranges raise `ValueError`.

`load_starred_days(path=None)` reads the default local file if present, otherwise
uses `importlib.resources.files('calendar_maker')` to read the bundled JSON.
An explicit `Path` must exist. It validates exact top-level keys, string arrays,
date ranges, and duplicates, then returns sets for fast membership testing.
Local files accept UTF-8 with or without a byte-order mark.

`is_starred_day(month, day, calendar='gregorian', starred_days=None)` performs
membership. A caller can pass the loaded snapshot; without one it loads the
effective default configuration. The existing three-argument call form remains
valid. Unknown calendar names return false for matching, while config/edit
validation rejects them.

`save_starred_days(path, snapshot)` serialises sorted canonical `MM-DD` strings,
writes a temporary UTF-8 JSON file in the destination directory, then atomically
replaces the destination. It expects a validated snapshot from the loader/CLI.
The parent directory is not created automatically. There is no multi-writer
lock; do not run concurrent edits of the same file.

## Project files and uv

| File/directory | Role |
| --- | --- |
| `pyproject.toml` | Project metadata, minimum Python requirement, runtime dependencies, console command, build backend |
| `.python-version` | Default interpreter selection `3.15`, independent of the minimum requirement |
| `uv.lock` | Cross-platform exact dependency resolution, download artifacts and hashes |
| `.venv` | Local isolated runtime/environment restored by uv; ignored by Git |
| `src\calendar_maker` | Source-layout Python package, installed editable during project sync |
| `assets` | Font archive, not read automatically; license/provenance must be checked |
| `calendar`, `logs` | Default generated output and diagnostics, ignored by Git |
| `.gitignore` | Excludes Python caches/build output, `.venv`, run logs/calendars, and PDF files |

Metadata declares `calendar-maker` version `0.1.0`, Python `>=3.12`, and the
console script `calendar-maker = "calendar_maker:main"`. Packaging uses
`uv_build>=0.13.5,<0.14.0`, not setuptools. The source layout is detected by the
backend; package data under `src\calendar_maker` is included in distributions,
including the starred-day JSON.

Declared dependencies (minimums, not exact installed versions):

| Dependency | Requirement | Current source usage |
| --- | --- | --- |
| `requests` | `>=2.34.2` | Holiday HTTP/JSON requests and request exceptions |
| `cnlunar` | `>=0.2.5` | Lunar/almanac computations and solar-term tables |
| `chinese-converter` | `>=1.1.1` | Traditional Chinese conversion |
| `beautifulsoup4` | `>=4.15.0` | Declared but not imported by current source |
| `html2image` | `>=2.0.7` | Declared but not imported by current source; PDF uses the browser subprocess directly |

The lockfile also resolves transitive dependencies such as HTTP certificates/
encoding utilities and the dependencies of the unused declared packages.
Those packages have not been removed as part of the starred-day change.
For exact versions, inspect `uv.lock` or run `uv tree`; do not assume the manifest
minimums are what uv installed.

`uv sync --locked` restores dependencies and the editable project;
`uv run --locked ...` runs within that environment.
`uv build` makes a source archive and wheel. Keep the manifest and lockfile
consistent when changing dependencies; use uv rather than editing the lockfile
manually. See [maintenance](maintenance.md) for concrete commands and checks.

The `dev` dependency group contains locked `pyinstaller>=6.22.3`; it is a build
tool, not a runtime dependency. The tag-triggered
[standalone-release workflow](standalone-releases.md) builds with Python 3.12 on
Windows, macOS, and Linux and collects the package/converter data explicitly.
The development pin remains 3.15; CI overrides it without editing that file.
