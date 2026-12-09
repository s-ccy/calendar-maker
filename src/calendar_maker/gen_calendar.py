import argparse
import calendar
import difflib
import logging
import math
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from datetime import date, datetime
from xml.sax.saxutils import escape

import chinese_converter
import requests

from .utils.chinese_calendar import get_chinese_calendar_day, get_solar_terms
from .utils.holiday_api_pull import get_hong_kong_bilingual_holidays, get_uk_holidays
from .utils.starred_days import (
    DEFAULT_STARRED_DAYS_FILE,
    StarredDays,
    is_starred_day,
    load_starred_days,
    parse_starred_date,
    save_starred_days,
)

DEFAULT_OUTPUT_DIR = 'calendar'
DEFAULT_LOG_DIR = 'logs'
MIN_YEAR = 1900
MAX_YEAR = 2100

# A3 landscape dimensions in pixels (at 96 DPI): 1587 x 1123
# Using slightly smaller to account for margins
PAGE_WIDTH = 1520
PAGE_HEIGHT = 1070
MARGIN = 20

HEADER_HEIGHT = 60
DAY_HEADER_HEIGHT = 40
CELL_WIDTH = (PAGE_WIDTH - 2 * MARGIN) / 7
CELL_HEIGHT = (PAGE_HEIGHT - 2 * MARGIN - HEADER_HEIGHT - DAY_HEADER_HEIGHT) / 6

HOLIDAY_RED_COLOR = '#990000'
FONT_FAMILY = 'Arial Unicode MS'
YI_COLOR = '#BB0000'
JI_COLOR = '#3366CC'

LUNAR_FONT_SIZE = 18
LUNAR_LINE_HEIGHT = 22
GZ_FONT_SIZE = 12
GZ_LINE_HEIGHT = 16
ASTRO_FONT_SIZE = 12
ASTRO_LINE_HEIGHT = 16
HOLIDAY_FONT_SIZE = 11
HOLIDAY_LINE_HEIGHT = 14
YIJI_FONT_SIZE = 7
YIJI_LETTER_SPACING = 0.5
YIJI_HORIZONTAL_MARGIN = YIJI_FONT_SIZE * 1.1
YIJI_VERTICAL_MARGIN = YIJI_FONT_SIZE * 0.2
YIJI_LINE_HEIGHT = YIJI_FONT_SIZE * 1.3

GLOW_FILTER = ' filter="url(#TextGlow)"'

# Hong Kong feed names (Traditional Chinese) mapped to the short names used on the calendar.
# Names not listed are shown as given by the feed.
HK_HOLIDAY_NAME_MAP = {
    '一月一日': '元旦',
    '農曆年初一': '春節',
    '農曆年初二': '春節',
    '農曆年初三': '春節',
    '農曆年初四': '春節',
    '耶穌受難節翌日': '耶穌受難節',
    '清明節翌日': '清明節補假',
    '復活節星期一': '復活節補假',
    '復活節星期一翌日': '復活節補假',
    '佛誕翌日': '佛誕補假',
    '重陽節翌日': '重陽節補假',
    '聖誕節後第一個周日': '聖誕節後第一個平日',
}

ZODIAC_SYMBOLS = {'白羊座': '♈', '金牛座': '♉', '双子座': '♊', '巨蟹座': '♋',
                  '狮子座': '♌', '处女座': '♍', '天秤座': '♎', '天蝎座': '♏',
                  '射手座': '♐', '摩羯座': '♑', '水瓶座': '♒', '双鱼座': '♓'}

MONTH_NAMES_ZH = ['一月', '二月', '三月', '四月', '五月', '六月',
                  '七月', '八月', '九月', '十月', '十一月', '十二月']
MONTH_NAMES_EN = ['January', 'February', 'March', 'April', 'May', 'June',
                  'July', 'August', 'September', 'October', 'November', 'December']
MONTH_ABBR_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
WEEKDAY_NAMES_ZH = ['日', '一', '二', '三', '四', '五', '六']
WEEKDAY_NAMES_EN = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
WEEKDAY_INITIALS_EN = ['S', 'M', 'T', 'W', 'T', 'F', 'S']


def setup_logging(log_dir):
    """Log everything to a file in log_dir and report progress on the console."""
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f'gen_calendar_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
    formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')

    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(logging.INFO)
    stream_handler.setFormatter(formatter)

    logging.basicConfig(level=logging.DEBUG, handlers=[file_handler, stream_handler])


def parse_year(value):
    try:
        year = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f'invalid year: {value!r}')
    if not MIN_YEAR <= year <= MAX_YEAR:
        raise argparse.ArgumentTypeError(f'year must be between {MIN_YEAR} and {MAX_YEAR}: {value}')
    return year


def build_parser():
    parser = argparse.ArgumentParser(
        description='Generate bilingual (Traditional Chinese / English) SVG wall calendars with '
                    'Hong Kong, UK and Chinese holidays, one SVG per month.')
    parser.add_argument('years', nargs='*', type=parse_year, metavar='YEAR',
                        help=f'one or more years to generate ({MIN_YEAR}-{MAX_YEAR}); '
                             'defaults to the current year')
    parser.add_argument('-o', '--output-dir', default=DEFAULT_OUTPUT_DIR,
                        help=f'base output directory; SVGs are written to OUTPUT_DIR/YEAR_zh/ '
                             f'(default: {DEFAULT_OUTPUT_DIR})')
    parser.add_argument('-l', '--log-dir', default=DEFAULT_LOG_DIR,
                        help=f'directory for log files (default: {DEFAULT_LOG_DIR})')
    parser.add_argument('--starred-days-file', type=pathlib.Path, metavar='PATH',
                        help=f'JSON configuration file; defaults to ./{DEFAULT_STARRED_DAYS_FILE} '
                             'if present, otherwise bundled dates')
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument('--list-starred-days', action='store_true',
                         help='list recurring starred dates and exit without generating calendars')
    actions.add_argument('--add-starred-day', nargs=2, metavar=('CALENDAR', 'MM-DD'),
                         help='add a gregorian or lunar date, save the configuration and exit')
    actions.add_argument('--remove-starred-day', nargs=2, metavar=('CALENDAR', 'MM-DD'),
                         help='remove a gregorian or lunar date, save the configuration and exit')
    return parser


def adjacent_month(year, month, delta):
    index = year * 12 + (month - 1) + delta
    return index // 12, index % 12 + 1


def grid_position(day):
    """Return (row, column) of a day in a Sunday-first 7-column grid."""
    first_column = (day['date'].replace(day=1).weekday() + 1) % 7
    index = day['day'] - 1 + first_column
    return index // 7, index % 7


def unique(items):
    return list(dict.fromkeys(items))


def dedupe_holidays(holidays):
    """Drop holiday names that are near-duplicates (similarity > 0.6) of an earlier name."""
    kept = []
    for name, region in holidays:
        if all(difflib.SequenceMatcher(None, name, other).ratio() <= 0.6 for other, _ in kept):
            kept.append((name, region))
    return kept


class CalendarSource:
    """Builds month data on demand and caches the holiday feeds per year."""

    def __init__(self, starred_days: StarredDays | None = None):
        self._holidays = {}
        self._months = {}
        self._starred_days = load_starred_days() if starred_days is None else starred_days

    def holidays(self, year):
        if year not in self._holidays:
            logging.info('Fetching holidays for %d', year)
            self._holidays[year] = {'hk': get_hong_kong_bilingual_holidays(year),
                                    'uk': get_uk_holidays(year)}
        return self._holidays[year]

    def month(self, year, month):
        key = (year, month)
        if key not in self._months:
            self._months[key] = self._build_month(year, month)
        return self._months[key]

    def _build_month(self, year, month):
        days = []
        for day_num in range(1, calendar.monthrange(year, month)[1] + 1):
            current = date(year, month, day_num)
            lunar = get_chinese_calendar_day(current)
            lunar_month = lunar['lunar_month']
            lunar_day = lunar['lunar_day']
            holidays = self.holidays(current.year)
            day_holidays = [(HK_HOLIDAY_NAME_MAP.get(item['tc'], item['tc']), 'hk')
                            for item in holidays['hk'].get(current, []) if item['tc']]
            day_holidays += [(name, 'uk') for name in holidays['uk'].get(current, [])]
            day_holidays += [(name, 'cn') for name in lunar['festivals']]
            days.append({
                'date': current,
                'day': day_num,
                'lunar': lunar,
                'starred': is_starred_day(month, day_num, 'gregorian', self._starred_days)
                           or is_starred_day(lunar_month, lunar_day, 'lunar', self._starred_days),
                'holidays': day_holidays,
                'red': current.weekday() == 6 or bool(holidays['uk'].get(current)),
            })
        return days


def svg_text(x, y, content, size, anchor='middle', fill=None, bold=False, family=FONT_FAMILY, extra=''):
    weight = ' font-weight="bold"' if bold else ''
    fill_attr = f' fill="{fill}"' if fill else ''
    return (f'<text x="{x}" y="{y}" font-size="{size}"{weight} text-anchor="{anchor}"{fill_attr} '
            f'font-family="{family}"{extra}>{escape(str(content))}</text>')


def lunar_display(day):
    lunar = day['lunar']
    if lunar['solar_term']:
        return lunar['solar_term']
    if lunar['lunar_day'] == 1:
        text = lunar['lunar_month_name']
        numeric_name = MONTH_NAMES_ZH[lunar['lunar_month'] - 1]
        if lunar['lunar_month'] > 1 and text != numeric_name:
            text += f'（{numeric_name}）'
        return text
    return lunar['lunar_day_name']


def draw_yiji(svg, x, y, title, items, color, align):
    """Draw the yi (align start, left side) or ji (align end, right side) list of a cell."""
    if not items:
        return
    if align == 'start':
        item_x = x + YIJI_HORIZONTAL_MARGIN
        title_x = x + YIJI_HORIZONTAL_MARGIN + YIJI_FONT_SIZE * 0.5 + YIJI_LETTER_SPACING * 0.5
        prefix = ''
    else:
        item_x = x + CELL_WIDTH - YIJI_HORIZONTAL_MARGIN
        title_x = x + CELL_WIDTH - (YIJI_HORIZONTAL_MARGIN + YIJI_FONT_SIZE * 0.5 + YIJI_LETTER_SPACING * 0.5)
        prefix = ' '
    title_y = y + YIJI_VERTICAL_MARGIN + YIJI_LINE_HEIGHT
    svg.append(svg_text(title_x, title_y, title, YIJI_FONT_SIZE, anchor=align, fill=color, bold=True))

    item_y = title_y + YIJI_LINE_HEIGHT
    spacing = f' letter-spacing="{YIJI_LETTER_SPACING}"'
    for item in items:
        svg.append(svg_text(item_x, item_y, prefix + item, YIJI_FONT_SIZE, anchor=align, fill=color, extra=spacing))
        item_y += YIJI_LINE_HEIGHT
        if item_y > y + CELL_HEIGHT - YIJI_VERTICAL_MARGIN - YIJI_LINE_HEIGHT * 0.5 and item != items[-1]:
            svg.append(svg_text(title_x, item_y - YIJI_LINE_HEIGHT * 0.5, '...', YIJI_FONT_SIZE,
                                anchor=align, fill=color, family=FONT_FAMILY))
            break


def draw_day(svg, day, x, y, state):
    """Draw one day cell. state carries the GZ year and astro sign last shown in the month."""
    lunar = day['lunar']
    date_x = x + CELL_WIDTH / 2
    date_y = y + 40

    draw_yiji(svg, x, y, '宜', unique(lunar['yi']), YI_COLOR, 'start')
    draw_yiji(svg, x, y, '忌', unique(lunar['ji']), JI_COLOR, 'end')

    svg.append(f'<rect x="{x}" y="{y}" width="{CELL_WIDTH}" height="{CELL_HEIGHT}" fill="url(#CellGradient)" />')

    date_color = HOLIDAY_RED_COLOR if day['red'] else 'black'
    svg.append(svg_text(date_x, date_y, day['day'], 40, fill=date_color, bold=True, family='Arial Black'))

    if day['starred']:
        svg.append(svg_text(x + CELL_WIDTH - 65, y + 30, '★', 32, fill='gold', extra=' fill-opacity="0.7"'))

    lunar_y = date_y + LUNAR_LINE_HEIGHT
    svg.append(svg_text(date_x, lunar_y, lunar_display(day), LUNAR_FONT_SIZE, fill='black', extra=GLOW_FILTER))

    gz_y = lunar_y + GZ_LINE_HEIGHT
    gz_year_prefix = f"{lunar['gz_year']}年 " if lunar['gz_year'] != state['gz_year'] else ''
    gz_text = f"{gz_year_prefix}{lunar['gz_month']}月 {lunar['gz_day']}日"
    svg.append(svg_text(date_x, gz_y, gz_text, GZ_FONT_SIZE, fill='black', extra=GLOW_FILTER))
    state['gz_year'] = lunar['gz_year']

    if lunar['astro'] and (lunar['astro'] != state['astro'] or day['day'] == 1):
        astro_y = gz_y + ASTRO_LINE_HEIGHT
        symbol = ZODIAC_SYMBOLS.get(lunar['astro'], '')
        astro_text = f"{symbol} {chinese_converter.to_traditional(lunar['astro'])}"
        svg.append(svg_text(date_x, astro_y, astro_text, ASTRO_FONT_SIZE, fill='black', extra=GLOW_FILTER))
        state['astro'] = lunar['astro']

    holidays = dedupe_holidays(day['holidays'])
    holiday_y = y + CELL_HEIGHT - HOLIDAY_LINE_HEIGHT * len(holidays)
    for name, region in holidays:
        color = HOLIDAY_RED_COLOR if region in ('hk', 'uk') else 'black'
        svg.append(svg_text(date_x, holiday_y, name, HOLIDAY_FONT_SIZE, fill=color, extra=GLOW_FILTER))
        holiday_y += HOLIDAY_LINE_HEIGHT


def draw_solar_terms(svg, x, y, width, year, terms):
    title_x = x + width / 2
    title_y = y + 20
    svg.append(svg_text(title_x, title_y, f'二十四節氣 Solar Terms {year}', 14, bold=True))

    line_height = 20
    current_y = title_y + 20
    current_x = x + 10
    num_columns = 4
    items_per_column = math.ceil(len(terms) / num_columns)
    column_width = (width - 10) / num_columns

    for index, term in enumerate(terms):
        column = index // items_per_column
        row = index % items_per_column
        text = f"{term['date'][5:]} {term['zh']}"
        svg.append(svg_text(current_x + column * column_width, current_y + row * line_height, text, 14, anchor='start'))


def draw_mini_calendar(svg, x, y, width, height, year, month, days):
    svg.append(svg_text(x + width / 2, y + 20, f'{MONTH_NAMES_ZH[month - 1]} {MONTH_ABBR_EN[month - 1]} {year}',
                        14, bold=True))

    mini_col_width = (width - 20) / 7
    header_y = y + 35
    for index in range(7):
        col_x = x + 10 + index * mini_col_width + mini_col_width / 2
        color = HOLIDAY_RED_COLOR if index == 0 else 'black'
        label = f'{WEEKDAY_NAMES_ZH[index]} {WEEKDAY_INITIALS_EN[index]}'
        svg.append(svg_text(col_x, header_y, label, 10, fill=color))

    mini_row_height = (height - 50) / len(calendar.monthcalendar(year, month))
    for day in days:
        row, column = grid_position(day)
        col_x = x + 10 + column * mini_col_width + mini_col_width / 2
        row_y = header_y + 15 + row * mini_row_height
        color = HOLIDAY_RED_COLOR if day['red'] else 'black'
        svg.append(svg_text(col_x, row_y, day['day'], 12, fill=color))


def create_svg_calendar(source, year, month, output_path):
    """Generate the SVG for one month."""
    days = source.month(year, month)
    first_lunar = days[0]['lunar']
    gz_header = f"{year} {first_lunar['gz_year']}年 屬{first_lunar['zodiac']}"

    svg = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{PAGE_WIDTH}" height="{PAGE_HEIGHT}" viewBox="0 0 {PAGE_WIDTH} {PAGE_HEIGHT}">',
        f'<rect width="{PAGE_WIDTH}" height="{PAGE_HEIGHT}" fill="white"/>',
        '''<linearGradient id="CellGradient" x1="0%" y1="0%" x2="100%" y2="0%">
    <stop stop-color="white" stop-opacity="0" offset="30%" />
    <stop stop-color="white" stop-opacity="1" offset="48%" />
    <stop stop-color="white" stop-opacity="1" offset="53%" />
    <stop stop-color="white" stop-opacity="0" offset="70%" />
</linearGradient>''',
        '''<filter id="TextGlow">
    <feFlood flood-color="rgb(255,255,255)" flood-opacity="1" in="SourceGraphic" />
    <feComposite operator="in" in2="SourceGraphic" />
    <feGaussianBlur stdDeviation="2" />
    <feComponentTransfer result="glow1">
    <feFuncA type="linear" slope="5" intercept="0" />
    </feComponentTransfer>
    <feMerge>
    <feMergeNode in="glow1" />
    <feMergeNode in="SourceGraphic" />
    </feMerge>
</filter>''',
        svg_text(MARGIN, MARGIN + 20, gz_header, 24, anchor='start', bold=True),
        svg_text(PAGE_WIDTH / 2, MARGIN + 40,
                 f'{MONTH_NAMES_ZH[month - 1]} {MONTH_NAMES_EN[month - 1]}', 36, bold=True),
    ]

    for index in range(7):
        x = MARGIN + index * CELL_WIDTH + CELL_WIDTH / 2
        y = MARGIN + HEADER_HEIGHT + 25
        color = HOLIDAY_RED_COLOR if index == 0 else 'black'
        svg.append(svg_text(x, y, f'{WEEKDAY_NAMES_ZH[index]} {WEEKDAY_NAMES_EN[index]}', 18,
                            fill=color, bold=True))

    grid_top = MARGIN + HEADER_HEIGHT + DAY_HEADER_HEIGHT
    state = {'gz_year': None, 'astro': None}
    for day in days:
        row, column = grid_position(day)
        draw_day(svg, day, MARGIN + column * CELL_WIDTH, grid_top + row * CELL_HEIGHT, state)

    for day in days:
        row, column = grid_position(day)
        x = MARGIN + column * CELL_WIDTH
        y = grid_top + row * CELL_HEIGHT
        svg.append(f'<rect x="{x}" y="{y}" width="{CELL_WIDTH}" height="{CELL_HEIGHT}" fill="none" stroke="gray" stroke-width="1"/>')

    prev_year, prev_month = adjacent_month(year, month, -1)
    next_year, next_month = adjacent_month(year, month, 1)
    draw_mini_calendar(svg, MARGIN + 5 * CELL_WIDTH, grid_top + 5 * CELL_HEIGHT, CELL_WIDTH, CELL_HEIGHT,
                       prev_year, prev_month, source.month(prev_year, prev_month))
    draw_mini_calendar(svg, MARGIN + 6 * CELL_WIDTH, grid_top + 5 * CELL_HEIGHT, CELL_WIDTH, CELL_HEIGHT,
                       next_year, next_month, source.month(next_year, next_month))
    draw_solar_terms(svg, MARGIN + 3 * CELL_WIDTH, grid_top + 5 * CELL_HEIGHT, CELL_WIDTH * 2, year,
                     get_solar_terms(year))

    svg.append('</svg>')
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(svg))


CHROME_COMMAND_NAMES = ('chrome', 'google-chrome', 'chromium', 'msedge')
CHROME_CANDIDATE_PATHS = (
    r'C:\Program Files\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files (x86)\Google\Chrome\Application\chrome.exe',
    r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
    r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe',
)


def find_chrome():
    """Return the path of a Chromium-based browser, or None if none is installed."""
    for name in CHROME_COMMAND_NAMES:
        path = shutil.which(name)
        if path:
            return path
    return next((path for path in CHROME_CANDIDATE_PATHS if os.path.exists(path)), None)


def write_pdf(svg_paths, pdf_path, title):
    """Print the SVGs as one PDF with one page per SVG, using headless Chrome/Edge.

    Printing a single HTML page in one browser run is much faster than converting each SVG separately.
    """
    chrome = find_chrome()
    if chrome is None:
        raise RuntimeError('Chrome or Edge is required to build the PDF but was not found')
    with tempfile.TemporaryDirectory() as temp_dir:
        pages = '\n'.join(f'<img src="{pathlib.Path(path).resolve().as_uri()}">' for path in svg_paths)
        html = (
            f'<!doctype html><html><head><meta charset="utf-8"><title>{title}</title><style>'
            f'@page {{ size: {PAGE_WIDTH}px {PAGE_HEIGHT}px; margin: 0; }}'
            'html, body { margin: 0; padding: 0; }'
            f'img {{ display: block; width: {PAGE_WIDTH}px; height: {PAGE_HEIGHT}px; page-break-after: always; }}'
            'img:last-child { page-break-after: auto; }'
            f'</style></head><body>{pages}</body></html>'
        )
        html_path = os.path.join(temp_dir, 'calendar.html')
        with open(html_path, 'w', encoding='utf-8') as f:
            f.write(html)
        command = [
            chrome,
            '--headless=new',
            '--disable-gpu',
            '--no-first-run',
            '--no-pdf-header-footer',
            f'--user-data-dir={os.path.join(temp_dir, "profile")}',
            f'--print-to-pdf={os.path.abspath(pdf_path)}',
            pathlib.Path(html_path).as_uri(),
        ]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=600, check=False)
        except subprocess.TimeoutExpired as error:
            raise RuntimeError(f'Chrome timed out while writing {pdf_path}') from error
    if result.returncode != 0 or not os.path.exists(pdf_path):
        raise RuntimeError(f'Chrome failed to write {pdf_path}: {result.stderr.strip()}')


def generate_year(source, year, output_dir):
    year_dir = os.path.join(output_dir, f'{year}_zh')
    os.makedirs(year_dir, exist_ok=True)
    svg_paths = []
    for month in range(1, 13):
        output_path = os.path.join(year_dir, f'{year}_{month:02d}.svg')
        create_svg_calendar(source, year, month, output_path)
        svg_paths.append(output_path)
        logging.info('Generated %s', output_path)
    pdf_path = os.path.join(year_dir, f'{year}_zh.pdf')
    write_pdf(svg_paths, pdf_path, f'{year} Calendar')
    logging.info('Generated %s', pdf_path)


def run_calendar_maker(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    managing_stars = args.list_starred_days or args.add_starred_day or args.remove_starred_day
    if managing_stars and args.years:
        parser.error('starred-day management commands cannot be combined with YEAR arguments')
    setup_logging(args.log_dir)
    try:
        starred_days = load_starred_days(args.starred_days_file)
        if args.list_starred_days:
            for calendar, dates in starred_days.items():
                print(f'{calendar}:')
                for month, day in sorted(dates):
                    print(f'  {month:02d}-{day:02d}')
            return 0
        if args.add_starred_day or args.remove_starred_day:
            calendar, value = args.add_starred_day or args.remove_starred_day
            starred_date = parse_starred_date(calendar, value)
            if args.add_starred_day:
                if starred_date in starred_days[calendar]:
                    raise ValueError(f'{calendar} {value} is already starred')
                starred_days[calendar].add(starred_date)
            else:
                if starred_date not in starred_days[calendar]:
                    raise ValueError(f'{calendar} {value} is not starred')
                starred_days[calendar].remove(starred_date)
            path = args.starred_days_file if args.starred_days_file is not None else pathlib.Path(DEFAULT_STARRED_DAYS_FILE)
            save_starred_days(path, starred_days)
            logging.info('Saved starred days to %s', path)
            return 0
    except (ValueError, OSError) as error:
        logging.error('%s', error)
        return 1
    source = CalendarSource(starred_days)
    try:
        for year in dict.fromkeys(args.years or [datetime.now().year]):
            logging.info('Generating calendar for %d', year)
            generate_year(source, year, args.output_dir)
    except requests.RequestException as error:
        logging.error('Failed to fetch holiday data: %s', error)
        return 1
    except RuntimeError as error:
        logging.error('%s', error)
        return 1
    logging.info('All calendars generated successfully in %s', args.output_dir)
    return 0


if __name__ == '__main__':
    sys.exit(run_calendar_maker())
