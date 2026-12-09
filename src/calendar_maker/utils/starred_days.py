import json
from datetime import date
from importlib.resources import files
from pathlib import Path
from tempfile import TemporaryDirectory

DEFAULT_STARRED_DAYS_FILE = 'starred_days.json'
CALENDARS = ('gregorian', 'lunar')
StarredDays = dict[str, set[tuple[int, int]]]


def parse_starred_date(calendar: str, value: str) -> tuple[int, int]:
    """Validate a recurring month/day, allowing Gregorian February 29."""
    if calendar not in CALENDARS:
        raise ValueError(f'unknown calendar {calendar!r}; use gregorian or lunar')
    parts = value.split('-')
    if len(parts) != 2 or not all(part.isascii() and part.isdigit() for part in parts):
        raise ValueError(f'invalid starred date {value!r}; use MM-DD')
    month, day = map(int, parts)
    if calendar == 'gregorian':
        try:
            date(2000, month, day)
        except ValueError as error:
            raise ValueError(f'invalid Gregorian starred date {value!r}: {error}') from error
    elif not (1 <= month <= 12 and 1 <= day <= 30):
        raise ValueError(f'invalid lunar starred date {value!r}; month must be 1-12 and day 1-30')
    return month, day


def load_starred_days(path: Path | None = None) -> StarredDays:
    """Read a local override, or bundled defaults if the default local file is absent."""
    local_path = path if path is not None else Path(DEFAULT_STARRED_DAYS_FILE)
    try:
        if path is None and not local_path.exists():
            text = files('calendar_maker').joinpath('data', DEFAULT_STARRED_DAYS_FILE).read_text(encoding='utf-8')
        else:
            text = local_path.read_text(encoding='utf-8-sig')
        data = json.loads(text)
        if not isinstance(data, dict) or set(data) != set(CALENDARS):
            raise ValueError('expected a JSON object with exactly "gregorian" and "lunar" keys')
        result: StarredDays = {}
        for calendar in CALENDARS:
            values = data[calendar]
            if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
                raise ValueError(f'{calendar} must be an array of MM-DD strings')
            dates = [parse_starred_date(calendar, value) for value in values]
            if len(set(dates)) != len(dates):
                raise ValueError(f'{calendar} contains duplicate dates')
            result[calendar] = set(dates)
        return result
    except ValueError as error:
        raise ValueError(f'invalid starred-day configuration ({local_path}): {error}') from error
    except OSError as error:
        raise OSError(f'cannot read starred-day configuration ({local_path}): {error}') from error


def save_starred_days(path: Path, starred_days: StarredDays) -> None:
    """Replace the configuration atomically so a failed write cannot truncate it."""
    data = {calendar: [f'{month:02d}-{day:02d}' for month, day in sorted(starred_days[calendar])]
            for calendar in CALENDARS}
    with TemporaryDirectory(prefix='.starred-days-', dir=path.resolve().parent) as temp_dir:
        temporary_path = Path(temp_dir) / DEFAULT_STARRED_DAYS_FILE
        temporary_path.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
        temporary_path.replace(path)


def is_starred_day(month: int, day: int, calendar: str = 'gregorian',
                   starred_days: StarredDays | None = None) -> bool:
    data = load_starred_days() if starred_days is None else starred_days
    return (month, day) in data.get(calendar, set())
