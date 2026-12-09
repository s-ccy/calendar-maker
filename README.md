# Calendar Maker

Generate printable wall calendars with Traditional Chinese and English headings,
Hong Kong public holidays, England and Wales bank holidays, Chinese festivals,
lunar dates, solar terms, and personal starred days.

Each requested year produces **12 monthly SVG images and one 12-page PDF**.
No account or API key is required. Internet access supplies public holiday data;
a locally installed Chrome, Chromium, or Edge browser prints the PDF.

## Standalone downloads

Tag-triggered GitHub Releases will provide `calendar-maker-windows.exe`, `calendar-maker-macos`,
and `calendar-maker-linux`, built on native GitHub Actions runners. They include
Python and required Python data, so users do **not** need Python or uv.
The browser and Chinese fonts remain external prerequisites.

See [standalone downloads and releases](docs/standalone-releases.md) for commands,
macOS/Linux `chmod u+x` instructions, architecture compatibility, and release
automation. In PowerShell, run the downloaded Windows binary with:

```powershell
.\calendar-maker-windows.exe 2027
```

## Source quick start (Windows PowerShell)

Open PowerShell in this project directory. Install [uv](https://docs.astral.sh/uv/getting-started/installation/)
if needed; this command installs it through Windows Package Manager:

```powershell
winget install --id astral-sh.uv -e
```

Restart PowerShell after installation. These commands install the project's pinned
Python runtime, restore the locked dependencies into `.venv`, and generate 2027:

```powershell
uv python install 3.15
uv sync --locked
uv run --locked calendar-maker 2027
```

Install [Chrome](https://www.google.com/chrome/) or
[Edge](https://www.microsoft.com/en-us/edge/download) first if neither is available.
The project declares Python **3.12 or later** and selects **3.15** in
`.python-version`. See [installation and prerequisites](docs/getting-started.md)
for alternatives, fonts, verification, and other operating systems.

Output: `calendar\2027_zh\2027_01.svg` through `2027_12.svg`, plus
`calendar\2027_zh\2027_zh.pdf`. Open the PDF and print landscape, fitting it to
your paper size. Check holiday coverage and Chinese glyphs before printing.

## Common commands

```powershell
# Generate multiple years, with separate output and log directories.
uv run --locked calendar-maker 2026 2027 -o ".\my calendars" -l ".\my logs"

# Inspect personal dates without generating calendars.
uv run --locked calendar-maker --list-starred-days

# Save a new recurring Gregorian date, then generate with those dates.
uv run --locked calendar-maker --add-starred-day gregorian 06-15
uv run --locked calendar-maker 2027

# Remove a recurring lunar date.
uv run --locked calendar-maker --remove-starred-day lunar 02-04

# Show all arguments.
uv run --locked calendar-maker --help
```

Stars mark special days; they do not add holiday names or make dates red.
Edit `starred_days.json` in your working directory, or let add/remove commands
create it from the bundled defaults. See the [starred-days support page](docs/starred-days.md)
for JSON examples, custom files, leap months, and validation rules.

## Documentation

Start at the [documentation home](docs/README.md):

| Guide | Audience and contents |
| --- | --- |
| [Getting started](docs/getting-started.md) | Everyone: Python, uv, browser, fonts, installation, first run |
| [Standalone releases](docs/standalone-releases.md) | Users and maintainers: downloads, permissions, platform limits, automated builds |
| [Using the tool](docs/usage.md) | Everyone: every argument, examples, output, printing, limitations |
| [Starred days](docs/starred-days.md) | Everyone: personal dates, editing JSON, list/add/remove commands |
| [Data sources and verification](docs/data-sources.md) | Users and maintainers: feeds, libraries, contracts, checks, alternatives |
| [Technical design](docs/technical-design.md) | Developers: every source module, data flow, rendering, uv packaging |
| [Testing and troubleshooting](docs/maintenance.md) | Users and developers: failure diagnosis, tests, upgrades, release checks |

## Important limits

- The CLI accepts years 1900-2100, but that is **not a guarantee of data coverage**.
  Government feeds publish limited year ranges; adjacent-year mini-calendars also
  need data. Check especially historical and distant-future output.
- "UK" means **England and Wales**, not Scotland or Northern Ireland.
- Sunday and England/Wales bank-holiday date numbers are red. Hong Kong holiday
  labels are red, but Hong Kong holidays alone do not turn the date number red.
- Lunar/auspicious-day information is cultural reference material, not advice.
- Layout, language, region, fonts, and PDF generation are not currently configurable
  by CLI. A browser is required for a successful complete generation.

## Development

The following runs the focused offline tests using Python's built-in test runner;
it requires no extra test package:

```powershell
uv run --locked python -m unittest discover -s tests -v
```

Source is under `src\calendar_maker`; no dependency changes are needed to customise
starred days. See [technical design](docs/technical-design.md) before changing
holiday providers or lunar libraries.