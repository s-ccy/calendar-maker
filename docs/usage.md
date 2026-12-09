# Command-line reference and output

[Documentation home](README.md) | [Installation](getting-started.md) |
[Starred days](starred-days.md)

## Invocation

Run from the project root after installation:

```text
uv run --locked calendar-maker [YEAR ...] [-o OUTPUT_DIR] [-l LOG_DIR]
    [--starred-days-file PATH]
    [--list-starred-days | --add-starred-day CALENDAR MM-DD |
     --remove-starred-day CALENDAR MM-DD]
```

Square brackets mean optional input; do not type the brackets. `YEAR ...` means
one or more year numbers separated by spaces. The vertical bars indicate mutually
exclusive alternatives. Options after `calendar-maker` belong to this project;
`--locked`, `--python`, and `--project` before it belong to uv.

## Every argument

| Argument | Input, default, and result |
| --- | --- |
| `YEAR` | Optional positional integer(s), inclusive range **1900-2100**. Without years, generate the current year according to the computer's local clock. Repeated years are generated only once, in first-occurrence order. This is a syntax limit, not a data-coverage guarantee. |
| `-o OUTPUT_DIR`, `--output-dir OUTPUT_DIR` | Base directory for generated calendars; default `calendar`. Creates a `YEAR_zh` subdirectory for each year. Relative paths use the working directory; quote paths containing spaces. |
| `-l LOG_DIR`, `--log-dir LOG_DIR` | Directory for timestamped UTF-8 logs; default `logs`. Created if absent. INFO-level progress appears on the console; DEBUG and higher are written to the file. Also used for starred-day operations. |
| `--starred-days-file PATH` | Explicit JSON file for personal dates. It must already exist. Without this option, use working-directory `starred_days.json` if present, otherwise the packaged defaults. An explicit path that is missing fails instead of silently loading defaults. |
| `--list-starred-days` | Print both calendar groups and sorted `MM-DD` dates, then exit. Does not fetch holidays, invoke a browser, create calendar output, or create the default JSON. |
| `--add-starred-day CALENDAR MM-DD` | Add one recurring date, save JSON, then exit. `CALENDAR` is exactly lowercase `gregorian` or `lunar`. A duplicate is an error. If no explicit file is selected and local JSON is absent, seed it from bundled defaults before saving. |
| `--remove-starred-day CALENDAR MM-DD` | Remove one recurring date and save JSON, then exit. An absent date is an error. The same file-selection and default-seeding rules apply as for add. |
| `-h`, `--help` | Print usage and argument descriptions, then exit successfully without initialising logs or configuration. |

List/add/remove cannot be combined with each other or with explicit years.
To edit and generate, run two commands. `-o` is irrelevant for these management
operations; `-l` still controls logs. Star-date validation accepts `2-4` as well
as `02-04`, and saves canonical `02-04`. See [all date rules](starred-days.md).

There are no options for choosing a single month, Scotland/Northern Ireland,
another language, page size, font, holiday URL, star labels, browser path,
skipping the PDF, or skipping remote data.

## Examples and expected results

Generate the current year; this writes files under `calendar\CURRENT_YEAR_zh`:

```powershell
uv run --locked calendar-maker
```

Generate 2026 and 2027; the repeated 2026 does not cause a second generation:

```powershell
uv run --locked calendar-maker 2026 2027 2026
```

Choose output/log locations; directories are created and existing calendar files
with the same names may be overwritten:

```powershell
uv run --locked calendar-maker 2027 --output-dir ".\family calendars" --log-dir ".\run logs"
```

Use an existing personal file rather than the default file:

```powershell
uv run --locked calendar-maker 2027 --starred-days-file ".\family.json"
```

Add, inspect, and then use a Gregorian anniversary:

```powershell
uv run --locked calendar-maker --add-starred-day gregorian 06-15
uv run --locked calendar-maker --list-starred-days
uv run --locked calendar-maker 2027
```

The first command writes local JSON; the second includes `06-15` under
`gregorian:`; the third places a star on June 15.

Remove the built-in lunar month 2, day 4 marker:

```powershell
uv run --locked calendar-maker --remove-starred-day lunar 02-04
```

From another directory, uv's `--project` locates the project, but the tool still
resolves relative paths against your current directory. Use explicit paths for
predictable configuration and output:

```powershell
uv run --locked --project "C:\dev\misc\calendar-maker" calendar-maker 2027 --starred-days-file "C:\Calendars\family.json" -o "C:\Calendars\output"
```

## Files and calendar appearance

For 2027 with default output:

```text
calendar\
  2027_zh\
    2027_01.svg
    2027_02.svg
    ... through 2027_12.svg
    2027_zh.pdf
logs\
  gen_calendar_YYYYMMDD_HHMMSS.log
```

The PDF has one month per page, January through December, printed by the browser
from those SVGs. The layout is **1520 x 1070 CSS pixels**, approximately
402 x 283 mm at 96 pixels/inch: A3-landscape-like, not an exact A3 page.
The calendar has seven Sunday-first columns and reserves six week rows.

- Sunday date numbers and England/Wales bank-holiday date numbers are dark red.
- Hong Kong and England/Wales holiday labels are red; traditional festival labels
  are black. HK holidays alone do not turn date numbers red.
- Holiday names are simplified by a Hong Kong name map and near-duplicate labels
  are suppressed at a text similarity ratio greater than 0.6. Some separate
  festivals can therefore merge; inspect crowded days.
- The lunar month name is shown on lunar day 1; otherwise the lunar day is shown.
  A solar term takes precedence over that label.
- Gan-Zhi year text is repeated at the start of a month or when it changes.
  Western zodiac text appears at the start or when the sign changes.
- Stars indicate a configured Gregorian **or** lunar match. Two matches produce
  one star, not two. Mini-calendars do not draw stars.
- Yi/Ji items are deduplicated and truncated with `...` when they exceed the cell.
  They are not authoritative recommendations.

## Viewing, printing, and sharing

Open SVGs in a modern browser for close inspection; open the PDF in a PDF viewer
for printing. Select landscape and "fit to page" when using A3, A4, or Letter.
Smaller paper makes the dense annotations harder to read. Disable extra print
headers/footers if your viewer adds them.

Before sharing, check personal starred dates and remove any private markers
you do not want visible. JSON contains only dates, not names, but those dates may
still be personal. The PDF and SVGs carry the stars; regenerating with empty
star lists removes them.

## Errors and exit status

- **0**: successful generation or management command/help.
- **1**: handled configuration/read/write failure, duplicate/missing star,
  holiday request failure, or browser/PDF runtime failure.
- **2**: argparse usage error, such as an invalid year, conflicting actions,
  a missing action argument, or explicit years with a management action.

Unexpected exceptions can print a traceback and produce a nonzero status; not
every provider-schema, lunar-range, logging, or output-file exception has a
friendly message. No rollback is performed on already generated months/years.
Check both exit status and output rather than accepting partial files as success.

In PowerShell, read the preceding program's status immediately:

```powershell
uv run --locked calendar-maker 2027
$LASTEXITCODE
```

See [maintenance](maintenance.md) for interpretation and recovery.
