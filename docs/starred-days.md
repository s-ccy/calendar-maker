# Starred days: personal special-date support

[Documentation home](README.md) | [All arguments](usage.md)

## What starred days do

Use starred days for recurring birthdays, anniversaries, or other special days.
A matching day cell gets a translucent **gold star**. Stars are independent of
public holidays: they do not add a label or change the date-number color.

There are two kinds:

- **Gregorian**: the ordinary calendar's month and day, e.g. June 15 every year.
- **Lunar**: the Chinese calendar's month and day, e.g. lunar month 2, day 4.
  Its ordinary calendar date changes each year.

The configuration contains month/day pairs only: no year, person name, note,
time, or per-date color. All requested years use the same configuration snapshot.
Changes take effect on the **next run**, not on existing SVG/PDF files.

## Where dates are stored

Selection order:

1. `--starred-days-file PATH`, when supplied. The explicit file must exist.
2. `starred_days.json` in your current working directory, when present.
3. Bundled template `src\calendar_maker\data\starred_days.json` otherwise.

The template travels with the Python package. Do not edit installed package files
to store personal dates: a reinstall can replace them. Local JSON **replaces**
the template completely; it is not merged with it.

List and generation do not create local JSON. A successful add/remove without
an explicit file creates local JSON from the template if none exists, preserving
the other default dates. Invalid operations do not create or modify it.

An explicit missing file is an error for list, add, remove, and generation.
Create it in an editor or copy the template first. Its parent directory must
exist and be writable. This protects against mistyped paths silently selecting
the wrong set of dates.

The built-in markers preserve the original project behavior:

| Calendar | Month/day pairs |
| --- | --- |
| Gregorian | `02-27`, `03-30`, `11-17`, `12-24` |
| Lunar | `02-04`, `02-21`, `10-20`, `11-10` |

## Option A: use the commands

List the effective dates; this needs neither holiday internet access nor a browser:

```powershell
uv run --locked calendar-maker --list-starred-days
```

Example output without a local override:

```text
gregorian:
  02-27
  03-30
  11-17
  12-24
lunar:
  02-04
  02-21
  10-20
  11-10
```

Add a date and persist it, then generate your calendar:

```powershell
uv run --locked calendar-maker --add-starred-day gregorian 06-15
uv run --locked calendar-maker 2027
```

Add a lunar date:

```powershell
uv run --locked calendar-maker --add-starred-day lunar 08-15
```

Remove an existing marker:

```powershell
uv run --locked calendar-maker --remove-starred-day gregorian 12-24
```

Each operation handles one date and exits; repeat commands for several changes.
Adding an existing date or removing an absent date fails with an error and leaves
the saved file unchanged. Do not combine these commands with years: edit first,
generate second.

For an existing custom JSON file, supply the option consistently on every command:

```powershell
uv run --locked calendar-maker --starred-days-file ".\family.json" --add-starred-day gregorian 06-15
uv run --locked calendar-maker --starred-days-file ".\family.json" --list-starred-days
uv run --locked calendar-maker 2027 --starred-days-file ".\family.json"
```

Using different working directories without explicit paths can select different
files. List your effective dates immediately before generation if unsure.

## Option B: edit JSON in a text editor

**JSON** is a plain-text data format, not a Python program. Use Notepad, VS Code,
or another text editor, not a word processor.

To start with the bundled dates, the following copies the template into a new
local file. `Copy-Item` can overwrite an existing file, so back it up first if
you already have one. `notepad` opens it for editing:

```powershell
Copy-Item ".\src\calendar_maker\data\starred_days.json" ".\starred_days.json"
notepad ".\starred_days.json"
```

Alternatively create a file named exactly `starred_days.json` with this content:

```json
{
  "gregorian": [
    "06-15",
    "12-24"
  ],
  "lunar": [
    "02-04",
    "08-15"
  ]
}
```

This selects **only** those four date rules. Save as UTF-8; Windows UTF-8 files
with a byte-order mark are also accepted. In Notepad, avoid accidentally saving
`starred_days.json.txt` (select "All files" in the Save dialog if necessary).

JSON rules:

- Keep exactly the two lowercase keys `"gregorian"` and `"lunar"`, each once.
- Each value is an array of quoted month-day strings.
- Use double quotes, a hyphen between month/day, and commas between items.
- Do not use comments or trailing commas.
- Empty arrays are allowed. Use the following to disable **all** stars:

```json
{
  "gregorian": [],
  "lunar": []
}
```

Validate and list the file before generating:

```powershell
uv run --locked calendar-maker --list-starred-days
uv run --locked calendar-maker 2027
```

For another filename, create it the same way and use `--starred-days-file`.
The list command checks structure and dates without calling holiday providers.
Invalid JSON, wrong keys/types, duplicate dates, or invalid dates produce an
explicit configuration error; they do not silently disable stars.

## Date validity and edge cases

| Rule | Behavior |
| --- | --- |
| Gregorian month/day | Must be a real date in a leap year: month 1-12, correct month length. `04-31` and `02-30` fail. |
| Gregorian `02-29` | Accepted; only matches in leap years. It is not moved to February 28 or March 1. |
| Lunar month/day | Month 1-12 and day 1-30. A lunar month may have only 29 days; a configured day 30 then simply has no match in that month. |
| Lunar leap months | Matches both ordinary and leap occurrences of the numbered month, preserving original behavior. There is no leap-only/ordinary-only selector. |
| Input format | `MM-DD` recommended. Unpadded ASCII digits like `2-4` work and are normalised to `02-04` on CLI save. Negative, nonnumeric, or full year dates fail. |
| Duplicates | Repeating a date within one calendar is an error, including equivalent `2-4` and `02-04`. The same pair in both calendars is valid. |
| Overlapping matches | A Gregorian match and lunar match on the same civil date produce one star. |
| Ordering | CLI saves each group in numeric month/day order, rewriting formatting. Direct-edit input order does not affect matching. |

Lunar numbers are not enough to guarantee that a date exists in every lunar year.
Use [the lunar checks](data-sources.md#chinese-calendar-calculations) to inspect
the civil date's lunar month/day when diagnosing a missing star.

## Verification, backup, and recovery

1. List the exact file you plan to use.
2. Generate a year in a separate output directory.
3. Inspect the month containing the expected Gregorian date, or use the lunar
   helper to locate the corresponding lunar date.
4. Confirm the star in the main month grid. Mini-calendars do not show stars.

Back up personal JSON before editing. This copies it to a specifically named
backup file (and overwrites that backup if it exists):

```powershell
Copy-Item ".\starred_days.json" ".\starred_days.backup.json"
```

To return to bundled defaults, rename or move the local override out of the
default filename and omit `--starred-days-file`. An empty file is **not** a reset;
it is invalid JSON. Empty arrays intentionally disable stars.

CLI saves use a temporary file in the same directory followed by an atomic
replacement, so failed writes do not truncate an existing configuration. They
do not lock against simultaneous editor/CLI changes: edit sequentially, not
concurrently.

Personal JSON is not automatically ignored by Git. Keep private files outside
the checkout and use explicit paths, or add your private filename to your local
Git exclude rules. Do not commit personal dates unintentionally. Other users
can create their own override without changing the program logic.
