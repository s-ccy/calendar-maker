# Calendar Maker documentation

Calendar Maker turns a year number into a printable calendar. A typical user
installs the prerequisites once, chooses personal special dates, runs one command,
and opens the resulting PDF. Developers can inspect the same information as
structured Python data and adapt the sources if an external service changes.

## Choose your route

**New to command-line tools?**

1. Choose a [standalone download](standalone-releases.md) (no Python/uv needed),
   or follow [getting started](getting-started.md) to run from source. It explains what each prerequisite
   is and how to install and check it.
2. Customise [starred days](starred-days.md), if desired.
3. Use the [command reference](usage.md), then open and print the PDF.
4. Use [troubleshooting](maintenance.md) if something fails or looks wrong.

**Maintaining or extending the project?**

1. Read [technical design](technical-design.md) for the source-module inventory,
   execution flow, rendering rules, and uv setup.
2. Read [data sources](data-sources.md) for precise input/output contracts and
   executable checks of external feeds and libraries.
3. Follow [maintenance](maintenance.md) for offline tests, integration checks,
   dependency changes, and replacement-provider acceptance criteria.
4. See [standalone releases](standalone-releases.md) for native executable builds
   and tag-triggered GitHub release publication.

## What you see on the calendar

| Feature | Meaning |
| --- | --- |
| Chinese and English month/weekday headings | Bilingual navigation; most lunar annotations remain Chinese |
| Gregorian day number | The ordinary civil calendar date; weeks begin on Sunday |
| Lunar month/day | The corresponding Chinese lunisolar calendar date |
| Solar term | One of 24 seasonal markers; replaces the lunar day label on that date |
| Gan-Zhi year/month/day | Traditional heavenly-stem/earthly-branch date notation |
| Animal zodiac and western zodiac signs | Traditional year animal and date-dependent star-sign annotations |
| Public holiday labels | Hong Kong and England/Wales government holiday information |
| Chinese festival labels | A selected set of traditional festivals from the lunar library |
| Gold star | Your recurring special date, such as a birthday or anniversary |
| Yi/Ji (`宜` / `忌`) lists | Traditional recommended/avoided activities, for cultural reference only |
| Mini-calendars | Previous and next month, including months across a year boundary |
| Solar-term panel | All 24 solar-term dates for the requested year |

SVG means **Scalable Vector Graphics**: a text-based image format that remains
sharp when enlarged. PDF means **Portable Document Format**: a document convenient
for viewing, sharing, and printing. The SVGs remain available for inspection even
if PDF creation fails.

## Before relying on the result

An HTTP success does not prove that a feed contains your chosen year. Compare
public holidays with official publications, confirm known lunar dates, and inspect
Chinese characters before printing. The tool is not a legal holiday authority.
It does not calculate Scotland/Northern Ireland bank holidays, provide an online
calendar service, or publish personal dates to a server.

Source command examples assume you run from the project root in Windows PowerShell
unless stated otherwise. Standalone examples use the downloaded binary's folder.
Relative output, log, and personal configuration paths
are based on the **current working directory**, not automatically the project root.
