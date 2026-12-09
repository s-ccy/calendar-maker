# Testing, troubleshooting, and maintenance

[Documentation home](README.md) | [Installation](getting-started.md) |
[Source checks](data-sources.md)

## First diagnosis

Read the last console message, the program's exit code, and the timestamped log.
For example, this lists logs newest first; replace the example log path with the
one from your run to read it:

```powershell
Get-ChildItem ".\logs" | Sort-Object LastWriteTime -Descending
Get-Content ".\logs\gen_calendar_YYYYMMDD_HHMMSS.log"
```

Logs can show "Fetching holidays" for the previous/following year because of
mini-calendars. Twelve "Generated ...svg" messages without a PDF success message
usually mean the SVG phase finished but printing failed.
Do not post private paths, personal dates, or unrelated sensitive log contents
publicly; redact them when asking for support.

## Common problems

| Symptom | Diagnosis and remedy |
| --- | --- |
| `uv` is not recognized | Install uv; restart the terminal; check `uv --version` and PATH. |
| Python cannot be found/downloaded | Check `.python-version`, `uv python list`, network access, and approved interpreter installations. Use explicit `--python` as described in installation. |
| `--locked` reports an out-of-date lockfile | Restore matching manifest/lockfile from the project, or deliberately update using uv as a maintainer. Do not remove `--locked` just to hide the mismatch. |
| Import/module errors | Run `uv sync --locked` from the root and run through `uv run --locked`, not an unrelated global Python. |
| Console launcher missing/broken | Rebuild only the project's editable installation with the repair command below. |
| Chrome/Edge required but not found | Run `find_chrome` check; install a supported browser or add its executable directory to PATH. Python `html2image` installation does not install Chrome. |
| Browser timeout/failure | Check browser version, process policy, disk space, output permissions, and isolated-profile creation. Try a fresh output directory. Do not add `--no-sandbox` as a workaround. |
| HTTP/TLS/timeout failure | Use independent public-feed checks; check approved proxy/certificate setup and official service status. Do not set `verify=False`. |
| Hang while fetching HK holidays | Current HK requests have no timeout. Interrupt with Ctrl+C, then use the bounded independent checks in the source guide. |
| `KeyError`, `IndexError`, JSON/date parsing traceback | External schema may have changed, or the lunar dependency may lack range coverage. Reproduce with the relevant adapter, not by changing the renderer first. |
| Missing holidays with no exception | The selected year may not exist in the rolling feed. Check counts, earliest/latest dates, and official publications. |
| "UK" holidays differ from your location | Only England/Wales is implemented; Scotland and Northern Ireland require a region-aware developer change. |
| Missing stars | List the exact config file; check Gregorian versus lunar numbering, local-file precedence, leap-year/day-30 rules, and regenerate. |
| Invalid starred configuration | Repair JSON keys/types/date strings; duplicate dates fail. An empty file is not valid; two empty arrays disable stars. |
| Chinese squares or cramped text | Install a licensed Chinese-capable font; inspect browser fallback and the fixed font/layout constants. |
| PDF exists but looks old or incomplete | Generate into a fresh directory, check timestamps and all 12 pages. A leftover PDF is not evidence that this run succeeded. |
| Permission denied saving files | Close viewers/editors that lock the target, select a writable directory, and check organizational access restrictions. Do not use administrator privileges as the first response. |

This repair command reinstalls **only the calendar-maker package** in the project
environment using the existing lockfile; it rebuilds its console-script launcher:

```powershell
uv sync --locked --reinstall-package calendar-maker
uv run --locked calendar-maker --help
```

As a diagnostic fallback, this invokes the same entry point directly and preserves
its exit status without relying on the generated console launcher:

```powershell
uv run --locked python -c "import sys; from calendar_maker import main; sys.exit(main())" --list-starred-days
```

## Offline tests

After dependencies are installed, this runs all current tests using the Python
standard-library test runner. No extra testing package or live holiday connection
is required:

```powershell
uv run --locked python -m unittest discover -s tests -v
```

The focused tests cover:

- Original built-in dates and local configuration precedence.
- JSON round-trip, UTF-8 BOM, empty arrays, malformed structure/types, invalid
  dates, duplicate normalized dates, and explicit missing files.
- Gregorian February 29 and lunar day/month bounds.
- Failed atomic replacement preserving existing configuration.
- Gregorian/lunar star selection in month data and a star rendered into SVG.
- CLI add/list/remove, no accidental generation, first local-file creation,
  duplicate/missing edits, explicit file selection, and year deduplication.
- Conflicting actions/year arguments and installed-entry-function status.

Holiday data is mocked for rendering tests. The SVG test uses the real lunar
dependency locally. These tests do **not** certify every lunar date, live feeds,
fonts, or browser output.

`tests\test_standalone.py` additionally checks a built executable's help, embedded
defaults, local/explicit configuration edits, and failure exit codes from temporary
working directories. It is skipped unless `CALENDAR_MAKER_EXECUTABLE` points to
a native executable. The release workflow sets that variable for all three
platforms; see [standalone build instructions](standalone-releases.md).

## Integration and visual checks

Run [independent data checks](data-sources.md), then the actual adapters. Verify
nonempty target-year data and dates/names against official sources.

The following generates a real calendar in a separate validation directory using
network feeds and the installed browser. It creates output/log files and may
overwrite an earlier validation run:

```powershell
uv run --locked calendar-maker 2026 -o ".\validation-output" -l ".\validation-logs"
Get-ChildItem ".\validation-output\2026_zh\*.svg" | Measure-Object
Invoke-Item ".\validation-output\2026_zh\2026_zh.pdf"
```

Expected: exit 0, **12 SVGs**, and a **12-page PDF**. Choose another covered year
if 2026 has rolled out of the feeds.

Inspect:

1. January and December neighboring mini-calendars.
2. A known lunar-new-year date, e.g. 2026-02-17 is lunar 1/1.
3. Gregorian/lunar special dates, and absence of stars for empty configuration.
4. Leap-year February, lunar leap-month boundaries, and a six-row month.
5. Sunday-first headings, red-date rules, holiday names, and solar-term panel.
6. Chinese glyphs, star/zodiac symbols, long holiday labels, Yi/Ji overflow.
7. PDF page order, no unexpected blank page, no browser headers/footers.

For a quick SVG/XML syntax check, this parses the twelve generated files and
asserts their count without changing them:

```powershell
@'
from pathlib import Path
from xml.etree import ElementTree

paths = sorted(Path('validation-output').joinpath('2026_zh').glob('*.svg'))
assert len(paths) == 12
for path in paths:
    root = ElementTree.parse(path).getroot()
    assert root.tag == '{http://www.w3.org/2000/svg}svg'
print('12 valid SVG documents')
'@ | uv run --locked python -
```

XML correctness does not prove visual correctness; check the browser/PDF yourself.
Use a PDF viewer's page count, or an approved PDF-inspection library if automated
page/text checks are required. The project does not currently depend on one.

## Dependency management

These commands inspect runtime availability and the current dependency tree; they
do not deliberately upgrade dependencies:

```powershell
uv python list
uv tree
```

For an intentional dependency change, `uv add`/`uv remove` update metadata,
lockfile, and environment; `uv lock --upgrade-package` updates one package's
resolution (and dependencies as needed), and `uv sync --locked` installs it:

```powershell
# Example: deliberately upgrade the lunar dependency in a development checkout.
uv lock --upgrade-package cnlunar
uv sync --locked
uv run --locked python -m unittest discover -s tests -v
```

Review the `uv.lock` diff and run lunar/source/integration checks before accepting
it. Avoid broad upgrades during a feed incident: separate network/schema fixes
from dependency changes. Preserve the supported Python minimum unless a runtime
support change is explicitly intended.

Before adding a replacement package, check license compatibility, repository
activity, supported interpreters, native/browser requirements, and trusted
distribution provenance. `beautifulsoup4` and `html2image` remain declared but
unused by the current code; removing them would be a separate dependency cleanup.

## Packaging checks

For native executable releases, see
[the tag-triggered PyInstaller workflow and smoke tests](standalone-releases.md#for-maintainers-how-release-automation-works).
The following checks concern Python package distributions rather than standalone
executables.

This builds a wheel and source archive into `dist`, potentially overwriting files
for the same version:

```powershell
uv build
```

Verify that the wheel includes `calendar_maker/data/starred_days.json`; otherwise
the default configuration will work from the source checkout but fail for
installed users. This reads the wheel ZIP without installing it:

```powershell
@'
from pathlib import Path
from zipfile import ZipFile
import json

wheels = list(Path('dist').glob('calendar_maker-*.whl'))
assert len(wheels) == 1, 'Select the intended wheel explicitly if several exist'
with ZipFile(wheels[0]) as wheel:
    data = json.loads(wheel.read('calendar_maker/data/starred_days.json'))
    assert set(data) == {'gregorian', 'lunar'}
print('Bundled configuration present')
'@ | uv run --locked python -
```

For a release, install the wheel into a fresh isolated environment, run help and
list from **outside** the checkout with no local config, then test explicit-file
edits and a real calendar run. Merely importing editable source is not a packaged
resource test. Do not publish private override files with distributions.

## Changing a provider safely

1. Reproduce the problem with independent HTTP/library checks.
2. Preserve the normalised contracts in [data sources](data-sources.md).
3. Add a small offline fixture test for the changed schema or date behavior.
4. Check multiple known holidays, substitute days, leap dates, and year boundaries.
5. Confirm English/Traditional Chinese pairing and text conversion expectations.
6. Generate a real full year with verified coverage and inspect the PDF.
7. Document source provenance, coverage, installation changes, and known gaps.

Do not replace failed downloads with success-shaped empty calendars, guessed
dates, or broadly swallowed exceptions. If authoritative data is unavailable,
report that clearly and avoid distributing the calendar as verified.
