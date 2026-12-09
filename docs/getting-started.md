# Installation and prerequisites

[Documentation home](README.md) | [Command reference](usage.md)

This page describes running **from source**. For a downloaded executable, follow
[standalone installation](standalone-releases.md): Python is embedded and uv is
not needed, but the browser, fonts, and holiday-network prerequisites still apply.

## 1. Obtain the project and open a terminal

Download the repository's ZIP from its hosting page and extract it, or use Git
to clone its repository URL. Git is a version-control program; it is optional for
running a downloaded ZIP, but useful for updating source and reviewing changes.
Obtain Git for Windows from [git-scm.com](https://git-scm.com/downloads/win).

Open the extracted project folder in File Explorer, then open PowerShell there.
Alternatively, the following changes directory to your checkout; replace the
example with your actual location:

```powershell
Set-Location "C:\dev\misc\calendar-maker"
```

You should see `pyproject.toml`, `uv.lock`, `.python-version`, and `src`.
A terminal accepts commands; press Enter after each command and wait for it to
finish. Do not include the Markdown code-block markers when copying.

## 2. Install uv

**uv** is a Python runtime, package, and project manager from Astral. It downloads
Python when requested, installs library dependencies, creates an isolated project
environment, and runs commands inside it. It is not the calendar program itself.

On Windows, the following installs uv through Windows Package Manager. `--id`
selects the package and `-e` requires its exact identifier:

```powershell
winget install --id astral-sh.uv -e
```

Restart PowerShell so it sees the updated PATH (the list of directories in which
Windows searches for commands). Check installation:

```powershell
uv --version
```

Expected: a line beginning `uv` followed by a version number.
If Windows Package Manager is unavailable, use the official
[uv installation guide](https://docs.astral.sh/uv/getting-started/installation/)
or its [release downloads](https://github.com/astral-sh/uv/releases). Follow your
organisation's installation policy. Inspect any downloaded installer before
running it; do not disable system-wide security controls.

On macOS, an existing Homebrew installation can install uv with `brew install uv`.
Linux users can use the official standalone installer or distribution package
manager. The uv/Python commands below are the same on all systems; use your
shell's path syntax instead of Windows backslashes.

## 3. Install Python and the dependencies

**Python** is the programming language interpreter that executes this project.
The project allows Python **3.12 or later** in `pyproject.toml`.
The checkout pins **3.15** in `.python-version`; uv uses this pin by default.
The lower bound is not a claim that every newer Python release has been tested.

These commands download the pinned interpreter, then restore the exact versions
in `uv.lock`. `--locked` refuses to change the lockfile if the project metadata
and lockfile disagree:

```powershell
uv python install 3.15
uv sync --locked
uv run --locked python --version
uv run --locked python -c "import requests, cnlunar, chinese_converter; print('Dependencies OK')"
```

Expected: Python 3.15.x and `Dependencies OK`. Downloads need internet access and
space in the uv cache and project directory.

`uv sync` creates `.venv`, a **virtual environment** containing this project's
interpreter and libraries. This keeps project dependencies separate from other
programs. `uv run` uses it automatically: no activation, administrator privileges,
or separate `pip install` is needed. Do not share or commit `.venv`; recreate it
with `uv sync --locked` on another computer.

If you already have Python, uv can use compatible installed interpreters. Python
can also be obtained from [python.org](https://www.python.org/downloads/).
For an explicit alternate runtime, use the same selection for sync and run:

```powershell
uv python install 3.12
uv sync --locked --python 3.12
uv run --locked --python 3.12 calendar-maker --help
```

This selects the alternative for those commands without editing the pin. Do not
run `uv python pin` merely to try a version: it changes `.python-version`.
If corporate downloads are blocked, ask your administrator for an approved Python,
package mirror, or proxy; do not turn off HTTPS certificate verification.

## 4. Install a browser for the PDF

**Chrome, Chromium, and Microsoft Edge** contain a browser rendering engine that
can print documents without opening a visible window. This is called **headless**
mode. Calendar Maker uses it to combine the monthly SVGs into one PDF.
The browser is a separate application, **not** a Python package installed by uv.

- Download [Google Chrome](https://www.google.com/chrome/) and run its installer; or
- use the installed Microsoft Edge on Windows, or obtain
  [Edge](https://www.microsoft.com/en-us/edge/download); or
- install Chromium using an approved operating-system package manager.

Check what Calendar Maker actually detects:

```powershell
uv run --locked python -c "from calendar_maker.gen_calendar import find_chrome; print(find_chrome())"
```

Expected: an executable path, not `None`. Detection searches PATH for `chrome`,
`google-chrome`, `chromium`, and `msedge`, then checks these Windows locations:

```text
C:\Program Files\Google\Chrome\Application\chrome.exe
C:\Program Files (x86)\Google\Chrome\Application\chrome.exe
C:\Program Files\Microsoft\Edge\Application\msedge.exe
C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe
```

For a nonstandard install, place its directory on PATH. For example, this updates
PATH **only in the current PowerShell session**:

```powershell
$env:Path = "C:\Tools\Chromium;$env:Path"
uv run --locked python -c "from calendar_maker.gen_calendar import find_chrome; print(find_chrome())"
```

Replace that example directory with the actual browser directory; it must contain
one of the recognised executable names. The tool does not search macOS application
bundles, and `Google Chrome` is not a recognised command name. See the
[macOS symlink/PATH setup](standalone-releases.md#browser-setup-on-macos).
There is no `--browser` or `--svg-only` option. Listing/editing starred days needs
no browser; a complete calendar run does.

The browser uses a temporary isolated profile, not your personal browser profile.
It reads generated local images for printing. The tool does not intentionally
upload your calendars; browser background behavior is controlled by the browser
and your organisation's policies.

## 5. Check Chinese fonts

Fonts determine whether Chinese text, zodiac symbols, and stars display correctly.
The SVG requests `Arial Unicode MS`; date numbers use `Arial Black`.
Neither font is embedded in the SVG by the Python code. A browser may fall back
to another font, changing line widths or producing blank squares.

Install a legitimately licensed Chinese-capable font through Windows Font Settings,
or use a freely available alternative such as
[Noto CJK](https://github.com/notofonts/noto-cjk). Installing an alternative does not
change the requested family: test browser fallback, or a developer can change
`FONT_FAMILY` in `gen_calendar.py` and regenerate. There is no CLI font option.

The repository includes `assets\Arial Unicode MS.zip`. The program does not read
or install it. Do **not** assume that possession of this archive grants permission
to install, redistribute, or embed the font; verify its license and provenance
before use. You do not need it if installed fonts render the output adequately.

## 6. Generate and check your first calendar

These commands show available arguments, inspect the default personal dates,
and generate a year. The final command makes output directories and files:

```powershell
uv run --locked calendar-maker --help
uv run --locked calendar-maker --list-starred-days
uv run --locked calendar-maker 2027
```

Expected: progress messages, twelve SVGs, and
`calendar\2027_zh\2027_zh.pdf`. Logs go to `logs`.
This command opens the PDF in your default viewer:

```powershell
Invoke-Item ".\calendar\2027_zh\2027_zh.pdf"
```

Confirm 12 pages, Chinese glyphs, known special dates, and holiday coverage.
If the selected year is not in the government feeds, choose a covered year or
follow the [source verification guide](data-sources.md).
See [usage](usage.md) for printing and [troubleshooting](maintenance.md) for failures.
