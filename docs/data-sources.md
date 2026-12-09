# Data sources, contracts, and independent verification

[Documentation home](README.md) | [Technical design](technical-design.md) |
[Testing and troubleshooting](maintenance.md)

## Where information comes from

| Information | Source | Runtime access |
| --- | --- | --- |
| HK public holidays | HKSAR Government / 1823 JSON calendar files through `res.data.gov.hk` | HTTPS GET of English and Traditional Chinese files |
| England/Wales bank holidays | GOV.UK bank-holidays JSON | HTTPS GET; only `england-and-wales` is selected |
| Chinese lunar dates, solar terms, Gan-Zhi, zodiac, Yi/Ji | Installed `cnlunar` library | Local computation and packaged tables; no lunar API request |
| Traditional Chinese text | Installed `chinese-converter` library | Local string conversion |
| Personal stars | Local JSON or packaged template | Local file only |
| Month lengths and weekdays | Python standard-library `calendar` and `datetime` | Local calculation |

An **API** is a defined way for software to request information. Here the "APIs"
are public JSON downloads: no account, request body, authentication, or API key.
**HTTPS GET** downloads a resource; the response status and JSON structure both
matter. Successful downloads can still contain no holidays for the requested year.

The tool does not download lunar tables, fonts, or converter dictionaries during
calendar generation. Initial uv installation downloads Python/packages separately.
There is no offline holiday cache, custom-source argument, or manual holiday-file
import feature at present.

## Hong Kong public holidays

Implementation: `src\calendar_maker\utils\holiday_api_pull.py`.

### Endpoints and inputs

The downloader requests one of these exact URLs:

```text
Traditional Chinese:
https://res.data.gov.hk/api/get-download-file?name=https%3A%2F%2Fwww.1823.gov.hk%2Fcommon%2Fical%2Ftc.json

English:
https://res.data.gov.hk/api/get-download-file?name=https%3A%2F%2Fwww.1823.gov.hk%2Fcommon%2Fical%2Fen.json

Simplified Chinese (supported by the helper, not requested by generation):
https://res.data.gov.hk/api/get-download-file?name=https%3A%2F%2Fwww.1823.gov.hk%2Fcommon%2Fical%2Fsc.json
```

The query's encoded `name` points to a remote 1823 calendar file. These are holiday
lists, not a parameterised "give me year X" service. The whole file is downloaded,
then filtered locally.

`get_hong_kong_holidays(year, lang='tc')` accepts an integer year and `tc`, `en`,
or `sc`. Other language codes raise `ValueError`. It calls `raise_for_status()`
and parses JSON, then selects events whose `dtstart[0]` begins with the year.
It currently supplies **no request timeout or retry policy**; a stalled connection
may need manual interruption. The independent checks below use explicit timeouts.

### Expected response and output

A minimal illustrative response (not the complete live feed):

```json
{
  "vcalendar": [
    {
      "vevent": [
        {
          "uid": "20260101@1823.gov.hk",
          "dtstart": ["20260101", {"value": "DATE"}],
          "summary": "一月一日"
        }
      ]
    }
  ]
}
```

Required assumptions:

- `vcalendar` is a nonempty array; only its first item is used.
- Its `vevent` is an array of event objects.
- `dtstart[0]` is an eight-digit `YYYYMMDD` string.
- Bilingual processing needs `uid` to join English and Traditional Chinese events.
- `summary` is used as the name; missing summaries become empty strings.
- Other fields, including `dtend`, are not used to expand multi-day ranges.

`get_hong_kong_holidays` returns a **list of raw events** for that year.
`get_hong_kong_bilingual_holidays(year)` requests English first, then Traditional
Chinese, pairs them by UID, and returns:

```python
{
    date(2026, 1, 1): [{'tc': '一月一日', 'en': 'The first day of January'}]
}
```

The example English wording is illustrative. An unmatched English UID produces
an empty `en` string. The renderer currently uses **only `tc`**, even though
English is fetched and retained in the adapter output. Empty `tc` names are not
rendered. `HK_HOLIDAY_NAME_MAP` in `gen_calendar.py` shortens some Chinese names;
unmapped names remain as received.

### Verify the remote files independently

Run this PowerShell here-string through the project's Python interpreter. It
downloads public feeds with 30-second timeouts, checks the schema and date strings,
prints coverage, and requires matching-year events and bilingual UIDs. It does
not write files. Change `year` to the year you need:

```powershell
@'
from datetime import datetime
import requests

year = 2026
by_language = {}
for language in ('tc', 'en'):
    url = ('https://res.data.gov.hk/api/get-download-file?name='
           'https%3A%2F%2Fwww.1823.gov.hk%2Fcommon%2Fical%2F'
           f'{language}.json')
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    data = response.json()
    assert isinstance(data['vcalendar'], list) and data['vcalendar']
    events = data['vcalendar'][0]['vevent']
    assert isinstance(events, list) and events
    dates = [datetime.strptime(e['dtstart'][0], '%Y%m%d').date() for e in events]
    selected = [e for e, d in zip(events, dates) if d.year == year]
    assert selected, f'{language}: no holidays for {year}'
    assert all(e['uid'] and e['summary'] for e in selected)
    by_language[language] = {e['uid'] for e in selected}
    print(language, 'coverage:', min(dates), 'to', max(dates),
          'selected events:', len(selected))
assert by_language['tc'] == by_language['en'], 'Bilingual UIDs differ'
print('HK schema and bilingual pairing OK')
'@ | uv run --locked python -
```

Expect nonempty counts and the final success line. Counts are not fixed forever:
updates and substitute holidays can change them. A mismatch here flags a feed
problem that the adapter's empty English-name behavior can otherwise conceal.
Compare actual dates/names with
[official HK general holidays](https://www.gov.hk/en/about/abouthk/holiday/)
and the [1823 calendar service](https://www.1823.gov.hk/en/public-holidays).

## England and Wales bank holidays

### Endpoint and contract

```text
https://www.gov.uk/bank-holidays.json
```

`get_uk_holidays(year)` downloads the entire resource with `timeout=30`, checks
HTTP status, selects `data["england-and-wales"]["events"]`, parses each
`date` as `YYYY-MM-DD`, and returns matching-year events as:

```python
{
    date(2026, 1, 1): ["New Year's Day"]
}
```

The feed also has `scotland` and `northern-ireland`; the project ignores them.
Minimal illustrative structure:

```json
{
  "england-and-wales": {
    "events": [
      {
        "title": "New Year's Day",
        "date": "2026-01-01",
        "notes": "",
        "bunting": true
      }
    ]
  }
}
```

Only `date` and `title` are used. Substitute-day information matters through the
actual event date; `notes` and `bunting` are not displayed. Empty selected-year
results are not treated as errors by the current adapter.

### Verification

This downloads and validates the public JSON with a timeout, prints its available
range and selected holidays, and rejects an uncovered year:

```powershell
@'
from datetime import datetime
import requests

year = 2026
response = requests.get('https://www.gov.uk/bank-holidays.json', timeout=30)
response.raise_for_status()
events = response.json()['england-and-wales']['events']
assert isinstance(events, list) and events
dates = [datetime.strptime(e['date'], '%Y-%m-%d').date() for e in events]
selected = [e for e, d in zip(events, dates) if d.year == year]
assert selected, f'No England/Wales holidays for {year}'
assert all(isinstance(e['title'], str) and e['title'] for e in selected)
print('Coverage:', min(dates), 'to', max(dates))
print('Selected:', selected)
'@ | uv run --locked python -
```

Compare with [GOV.UK bank holidays](https://www.gov.uk/bank-holidays).
Do not use the current rolling JSON to infer a complete historical calendar.

## Chinese calendar calculations

Implementation: `src\calendar_maker\utils\chinese_calendar.py`, using
[`cnlunar`](https://github.com/OPN48/cnlunar). This is not the similarly named
third-party `chinese_calendar` package; `chinese_calendar.py` is the project's
own adapter.

cnlunar documents local tables/algorithms based on Hong Kong Observatory calendar
data and traditional almanac material. The project does not independently verify
every date or Yi/Ji rule. Its adapter constructs:

```python
cnlunar.Lunar(datetime(year, month, day, 9, 0, 0), godType='8char')
```

Input to `get_chinese_calendar_day` is a Python `datetime.date`. A fixed naive
(timezone-unaware) 09:00 is used, not your current time or a user-selected birth
time. This stabilises daily calculations but is not a timezone conversion
service.

### Output fields

| Key | Type and meaning |
| --- | --- |
| `lunar_month` | Integer numbered lunar month, normally 1-12 |
| `lunar_month_name` | Traditional Chinese month name with terminal size markers `大`/`小` removed |
| `lunar_day` | Integer lunar day, normally 1-30 |
| `lunar_day_name` | Traditional Chinese day name, such as `初一` |
| `solar_term` | Traditional Chinese term name on that date; otherwise empty string |
| `gz_year`, `gz_month`, `gz_day` | Gan-Zhi strings from cnlunar's year/month/day eight-character fields |
| `zodiac` | Traditional Chinese year-animal name |
| `astro` | cnlunar's western zodiac name, intentionally **not converted**, for the renderer's simplified-Chinese symbol lookup |
| `festivals` | List of selected Traditional Chinese festival names |
| `yi`, `ji` | Lists of Traditional Chinese recommended/avoided activities |

Festival selection calls `get_legalHolidays()` and `get_otherLunarHolidays()`.
For each returned string, it examines the text before the first hyphen and keeps
only names in `TRADITIONAL_FESTIVALS`. It is not a complete mainland public-holiday
calendar. The selected names are Spring Festival, Lantern Festival, Qingming,
Dragon Boat Festival, Mid-Autumn Festival, Double Ninth, Qixi, Laba, Dragon Head
Raising, Zhongyuan, Xiayuan, Cold Clothes Festival, and Little New Year.
Which appear depends on cnlunar's output; compound strings are not fully split.

`get_solar_terms(year)` returns 24 date-sorted dictionaries:

```python
[
    {'date': '2026-01-05', 'zh': '小寒'},
    {'date': '2026-01-20', 'zh': '大寒'},
    # ... remaining terms ...
    {'date': '2026-12-22', 'zh': '冬至'}
]
```

The library is initialised on January 5 at 09:00 and its
`thisYearSolarTermsDic` is read. The adapter returns dates, not precise term times.
Its output does not expose a lunar leap-month flag; star matching therefore treats
ordinary and leap versions of a numbered month alike.

### Verification and known example

This runs offline after dependencies are installed, checks a known Lunar New Year,
validates the solar-term shape/order, and prints the complete daily record:

```powershell
@'
from datetime import date
from calendar_maker.utils.chinese_calendar import get_chinese_calendar_day, get_solar_terms

day = get_chinese_calendar_day(date(2026, 2, 17))
assert (day['lunar_month'], day['lunar_day']) == (1, 1)
assert day['lunar_day_name'] == '初一'
assert '春節' in day['festivals']
assert isinstance(day['yi'], list) and isinstance(day['ji'], list)
terms = get_solar_terms(2026)
assert len(terms) == 24
assert len({term['date'] for term in terms}) == 24
assert [term['date'] for term in terms] == sorted(term['date'] for term in terms)
assert all(date.fromisoformat(term['date']).year == 2026 for term in terms)
assert all(term['zh'] for term in terms)
print(day)
print(terms)
'@ | uv run --locked python -
```

Compare several dates against the
[Hong Kong Observatory Gregorian/Lunar calendar conversion tables](https://www.hko.gov.hk/en/gts/time/conversion.htm),
especially Lunar New Year, leap-month boundaries, lunar day 1, day 29/30, and
solar-term transitions. A single known-date test is not full astronomical
certification.

The CLI accepts 1900-2100, but the dependency's table limits and adjacent-month
requests can be stricter. January needs the previous December and December needs
the following January: boundary-year generation may request 1899 or 2101. Test
the **whole year** before claiming support; do not infer success from parser
acceptance or from one date.

## Chinese text conversion

[`chinese-converter`](https://github.com/zachary822/chinese-converter) converts
Simplified Chinese strings to Traditional Chinese. The project's adapter calls
`chinese_converter.to_traditional(text)` for month/day names, solar terms,
festival names, zodiac animals, and Yi/Ji activities. The renderer separately
converts the western zodiac display name after its symbol lookup.

Input is a Python string; output is a Python string. This is character/phrase
conversion, **not English translation**. It does not guarantee local Hong Kong
terminology or fix missing fonts. HK feed names already arrive as Traditional
Chinese and are not passed through this converter.

This offline check verifies the installed conversion API:

```powershell
uv run --locked python -c "import chinese_converter; result = chinese_converter.to_traditional('简体中文'); print(result); assert result == '簡體中文'"
```

The upstream project describes dictionary-based monogram/bigram selection.
Its dictionary-source downloads are resources for the library's development,
not prerequisites users must download for Calendar Maker. Review upstream
licensing before copying dictionary data: the library's code license does not
automatically grant identical rights to every source dictionary.

For a replacement, compare real phrases including festival names, activity names,
`马`/`馬`, `龙`/`龍`, and characters with multiple traditional forms.
Keep `astro` in the renderer's expected lookup form or update the symbol map too.

## Adapter-level check

After independent remote-schema checks, exercise the actual project adapters.
This prints date counts and representative entries; it performs live requests:

```powershell
@'
from calendar_maker.utils.holiday_api_pull import get_hong_kong_bilingual_holidays, get_uk_holidays

year = 2026
hk = get_hong_kong_bilingual_holidays(year)
uk = get_uk_holidays(year)
assert hk and uk, 'At least one feed has no selected-year holidays'
assert all(day.year == year for day in hk)
assert all(day.year == year for day in uk)
print('HK dates:', len(hk), 'sample:', next(iter(hk.items())))
print('England/Wales dates:', len(uk), 'sample:', next(iter(uk.items())))
'@ | uv run --locked python -
```

HK adapter requests have no timeout; interrupt a stalled run rather than waiting
indefinitely. Full generation caches both feeds per year only within the process.
Mini-calendars can fetch the neighboring years, so a single requested year can
cause requests for three years.

## If a source stops working

Distinguish these cases before changing code:

1. **Network/HTTP failure**: DNS, proxy, TLS, timeout, 404/403, or server outage.
   Check official pages and retry later; preserve certificate verification.
2. **Schema change**: HTTP 200 but renamed/missing keys, different date format,
   invalid JSON, or bilingual UID mismatch. Capture a permitted public sample,
   update the adapter, and add an offline fixture test.
3. **Coverage gap**: valid JSON but no selected-year events. Locate an official
   publication/archive for that year, not an arbitrary calendar website.
4. **Semantic/library change**: wrong lunar dates, changed festival rules, or
   changed conversion terminology. Reproduce on known dates and compare with
   independent references before upgrading/replacing.

Candidate sources to evaluate (not plug-and-play supported options):

- HK: the 1823 service's direct JSON/ICS resources or official general-holiday
  publications. An ICS replacement needs an actual iCalendar parser and UID/date
  mapping; do not treat it as the same JSON schema.
- England/Wales: official GOV.UK publications or archived official data. Preserve
  the correct regional jurisdiction and substitute dates.
- Lunar: HKO conversion tables or a maintained library such as
  [`lunar-python`](https://github.com/6tail/lunar-python). A date converter alone
  is not enough to replace Gan-Zhi, solar terms, western zodiac, festivals, and
  Yi/Ji; evaluate every field and supported year boundary.
- Traditional Chinese: a maintained conversion library such as
  [OpenCC](https://github.com/BYVoid/OpenCC), with an appropriate regional
  configuration and verified string-to-string adapter.

Check availability, licenses, maintenance, Python compatibility, download
provenance, and additional native dependencies before adoption. Do not silently
replace authoritative holiday data with guessed dates or empty results.
There are no runtime provider-selection switches; replacements require developer
changes in the adapters and validation of the normalized contracts above.
