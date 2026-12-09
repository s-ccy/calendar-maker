# Standalone downloads and GitHub Releases

[Documentation home](README.md) | [Prerequisites](getting-started.md) |
[Starred days](starred-days.md)

## For users: run without installing Python or uv

Download the appropriate asset from this repository's **GitHub Releases** page:

| Asset | Platform |
| --- | --- |
| `calendar-maker-windows.exe` | Windows, native architecture of `windows-latest` (normally x86-64) |
| `calendar-maker-macos` | macOS, native architecture of `macos-latest`; not a universal Intel/Apple Silicon binary |
| `calendar-maker-linux` | Linux, native architecture of `ubuntu-latest` (normally x86-64), with a compatible glibc |

Each executable contains Python, the imported Python libraries, the Chinese
converter's dictionaries, and the default starred-day JSON. **Python and uv are
not required on the user's computer.** Chrome/Chromium/Edge and suitable Chinese
fonts are **still required for PDF generation** and are not bundled. Internet
access is still required to fetch public holidays. Starred-day management works
without a browser or holiday connection.

These are terminal programs, not graphical installers. Open a terminal in a
writable folder where you want calendars, logs, and personal configuration.
Running by double-clicking can hide progress/errors or use an unexpected working
directory.

Only download from the project's trusted release page. These builds are not
publisher-signed on Windows or notarised on macOS; operating-system warnings can
occur. Verify provenance and follow your organisation's policy. Do not disable
SmartScreen, Gatekeeper, antivirus, or other system-wide protections to run them.

### Windows

Save the executable in your chosen folder. In PowerShell, these commands display
help, list default markers, add an anniversary, and generate 2027. The add command
creates/updates local JSON; generation creates calendar and log files:

```powershell
.\calendar-maker-windows.exe --help
.\calendar-maker-windows.exe --list-starred-days
.\calendar-maker-windows.exe --add-starred-day gregorian 06-15
.\calendar-maker-windows.exe 2027
```

For a path containing spaces, PowerShell's `&` call operator invokes it:

```powershell
& "C:\My Calendars\calendar-maker-windows.exe" 2027 -o "C:\My Calendars\output"
```

No Unix-style `chmod` is needed on Windows.

### macOS and Linux: restore executable permission

Browser downloads and GitHub release assets may not preserve the executable
permission bit. `chmod u+x` grants **only your user** execute permission on the
named file; it does not grant write access to everyone or alter other files.
Run the following in the directory containing the trusted downloaded binary:

macOS:

```sh
chmod u+x ./calendar-maker-macos
./calendar-maker-macos --help
./calendar-maker-macos --list-starred-days
./calendar-maker-macos --add-starred-day gregorian 06-15
./calendar-maker-macos 2027
```

Linux:

```sh
chmod u+x ./calendar-maker-linux
./calendar-maker-linux --help
./calendar-maker-linux --list-starred-days
./calendar-maker-linux --add-starred-day gregorian 06-15
./calendar-maker-linux 2027
```

The `./` prefix runs the file in the current directory; it is not usually on PATH.
Do not use `sudo` or `chmod 777`. If macOS blocks an unnotarised download, permission
changes alone do not resolve Gatekeeper: verify the release, then use the
operating system's per-app approval process if permitted by your organisation.
Do not globally disable Gatekeeper or indiscriminately remove quarantine flags.

### Browser setup on macOS

Install Chrome from its official website. The application bundle's executable is
usually named `Google Chrome`, which is **not** one of the command names the tool
searches for. If no recognised browser is already on PATH, these commands create
a user-owned `google-chrome` symlink and update PATH for this terminal session:

```sh
mkdir -p "$HOME/.local/bin"
ln -s "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" "$HOME/.local/bin/google-chrome"
export PATH="$HOME/.local/bin:$PATH"
command -v google-chrome
./calendar-maker-macos 2027
```

Check that the application path exists first. If the symlink name already exists,
`ln -s` fails rather than overwriting it; inspect that file before making changes.
The PATH change lasts only for this session; follow your shell's configuration
instructions if you want to make it persistent. Edge/Chromium need equivalent
recognised command names if installed outside PATH.

On Linux, a distribution's Chrome/Chromium package typically provides a recognised
command. Verify with `command -v google-chrome` or `command -v chromium`. Some
distributions use different names; configure an approved matching PATH entry.
See [browser/font prerequisites](getting-started.md) for the detection rules.

### Configuration and output are unchanged

All [tool arguments](usage.md) also work in standalone mode; replace
`uv run --locked calendar-maker` with the binary invocation for your system.

The effective configuration is still:

1. An existing explicit `--starred-days-file PATH`.
2. Working-directory `starred_days.json`.
3. The bundled defaults.

A successful add/remove creates local JSON from defaults when needed. For direct
editing without a source checkout, create `starred_days.json` in a text editor
using the [support-page JSON example](starred-days.md#option-b-edit-json-in-a-text-editor).
Do not attempt to edit the embedded JSON inside the executable.

Generated SVG/PDF files still go under `calendar/YEAR_zh` by default; logs go under
`logs`. Relative paths use the terminal's working directory, not the executable's
location. The one-file executable extracts runtime files into a temporary folder
at startup, so it needs a writable temporary directory and may start more slowly
than a source installation. Temporary extraction is not a permanent Python install.

### Platform limitations

- A Windows executable cannot run natively on macOS/Linux, and vice versa.
- One native macOS build does not guarantee both Intel and Apple Silicon support.
  Runner labels can change architecture over time; verify the target before
  distributing to users. Add explicit architecture runners if both are required.
- Linux binaries built on `ubuntu-latest` may require a newer glibc than older
  distributions provide. They are not static, universally portable Linux binaries
  and are not guaranteed to run on Alpine/musl. Build on the oldest supported
  compatible distribution/container if broader Linux compatibility is required.
- On Unix, `file ./calendar-maker-macos` or `file ./calendar-maker-linux` identifies
  the downloaded architecture. `uname -m` identifies the host architecture.
  "Exec format error", "Bad CPU type", or "GLIBC_... not found" is a compatibility
  issue, not something `chmod` fixes.
- A `noexec` temporary filesystem can prevent PyInstaller extraction from running.
  Ask your administrator for an approved executable temporary directory; do not
  remount shared/system filesystems or disable security policies.
- The workflow's offline smoke tests verify startup and configuration management,
  not fonts, live provider availability, or full PDF rendering on every system.
  Check a complete calendar before publishing it as verified.

## For maintainers: how release automation works

Workflow: `.github/workflows/release.yml`.

Pushing a tag matching **`v*`** starts three independent native build jobs:

1. Check out the tagged source with a read-only repository token.
2. Install a pinned uv version and select Python **3.12**, the project's declared
   minimum, overriding the source checkout's 3.15 development pin only in CI.
3. Run `uv sync --frozen`, including the locked `dev` group with PyInstaller.
4. Run the focused offline source tests.
5. Build one native executable with PyInstaller.
6. Run standalone tests from temporary directories outside the source checkout.
7. Upload the tested binary as a one-day Actions artifact.

Only after **all three builds pass**, one publish job downloads the binaries,
creates/updates the tag's GitHub Release with `softprops/action-gh-release`, and
attaches the three exact asset names. Only that job receives `contents: write`.
Publisher concurrency prevents this workflow's runs for the same tag from
uploading simultaneously. Build jobs do not compete to create a release.

Release notes are generated automatically. Tags containing a hyphen, such as
`v0.2.0-rc.1`, are marked prereleases. The `v*` trigger itself is intentionally
broad: it does not validate semantic versioning.
Action revisions are pinned to verified commit SHAs; update them deliberately
when their runtimes/security fixes require it. Repository/organisation policies
must permit the selected third-party actions and release-write permission.
The built-in GitHub token is sufficient; no personal access token is required
for releases in the same repository.

### Why the build command differs from a minimal example

The project has no `src/your_app/main.py`. It uses
`src/calendar_maker/__main__.py`, a small launcher that imports the package entry
point with an absolute import and preserves its exit status. Pointing PyInstaller
at `gen_calendar.py` directly would run its relative imports outside a package.

The build uses `uv run --frozen python -m PyInstaller`, equivalent to invoking the
`pyinstaller` command but explicitly using the selected project's Python.
It passes:

| Option | Purpose |
| --- | --- |
| `--onefile` | Embed the interpreter, imported libraries, and collected data in one compressed executable |
| `--name ...` | Distinct platform-specific release filenames; Windows adds `.exe` automatically |
| `--paths src` | Resolve this project's source-layout package during analysis |
| `--collect-data calendar_maker` | Include bundled default starred-date JSON |
| `--collect-data chinese_converter` | Include the converter's JSON dictionaries and text mapping files; missing them causes startup failure |
| `--optimize 1` | Remove Python assertion statements from bundled bytecode; retain docstrings and normal exception-based validation |
| `--strip` (macOS/Linux only) | Remove native debug symbols; not applied to Windows where PyInstaller discourages it |
| `--noupx` | Avoid automatic external UPX processing, which can corrupt some binaries and is not supported reliably on macOS/Linux |
| `--clean`, `--noconfirm` | Clean PyInstaller build cache and overwrite build output without an interactive prompt |
| `--specpath build` | Keep generated spec files under the already ignored build directory |

PyInstaller analyses imports rather than bundling the entire virtual environment.
CI disables user-site Python packages so unrelated per-user installations cannot
inflate or contaminate the bundle.
Unused declared packages, the browser, fonts, project docs, and personal overrides
are not deliberately collected. Do not use broad `--collect-all` or bundle the font
archive/browser merely to make installation "self contained".

These are conservative small-bundle settings, **not a guarantee of the absolute
smallest possible binary**. Interpreter/library versions and platform binaries
affect size. Measure actual artifacts before changing Python versions, excluding
modules, stripping more aggressively, or enabling extra compression. Keep required
HTTP/TLS libraries and converter data. `--optimize 2` removes docstrings too; it is
not used because third-party packages may rely on them. If runtime logic begins
using assertions for required validation, replace those with explicit checks or
remove `--optimize 1`.

`--frozen` uses the lockfile without checking/re-resolving whether it matches the
manifest. It is not the same validation as `--locked`: maintain and commit a
consistent `pyproject.toml` and `uv.lock` before tagging.

### Create a release tag

First review and commit the workflow, launcher, tests, documentation, manifest,
and lockfile. Push that commit to your GitHub repository. The workflow must exist
in the **tagged commit**; creating a tag for older source does not use newer code.

For a version change, edit `project.version` in `pyproject.toml`, then run `uv lock`
to update project metadata in the lockfile and commit both. A Git tag does **not**
automatically update the Python package version.

After verifying the intended commit, these commands create an annotated local
version tag and push **that tag only** to the configured `origin`, triggering
the workflow and release publication. Choose an unused version; do not move an
existing public release tag:

```powershell
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin v0.1.0
```

Watch the repository's **Actions** page. If any build fails, inspect its logs;
no publish job runs. Correct the source and use a new version tag. A rerun of a
successful tag can update existing assets; avoid changing a public release's
contents without communicating that to users.

### Build locally on your native operating system

These commands install the locked development dependencies for Python 3.12 and
build a Windows one-file binary. They may recreate the project's `.venv` with
that interpreter and overwrite `build`/`dist` outputs:

```powershell
uv sync --frozen --python 3.12
uv run --frozen --python 3.12 python -m PyInstaller --onefile --noconfirm --clean --noupx --optimize 1 --name calendar-maker-windows --specpath build --paths src --collect-data calendar_maker --collect-data chinese_converter .\src\calendar_maker\__main__.py
$env:CALENDAR_MAKER_EXECUTABLE = (Resolve-Path ".\dist\calendar-maker-windows.exe").Path
uv run --frozen --python 3.12 python -m unittest discover -s tests -p test_standalone.py -v
Remove-Item Env:\CALENDAR_MAKER_EXECUTABLE
```

On macOS/Linux, use the appropriate `--name`, Unix-style paths, and `--strip`
as in the workflow. You cannot use this command on Windows to cross-build their
executables. To return to the checkout's normal Python pin, run `uv sync --locked`.

For deeper verification, launch the built binary from a fresh folder, list the
defaults, edit stars, and generate a covered year using a real installed browser.
Compare SVG count, PDF page count, fonts, holiday data, and exit status with the
[integration checklist](maintenance.md#integration-and-visual-checks).
