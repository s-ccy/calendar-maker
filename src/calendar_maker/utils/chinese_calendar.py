import chinese_converter
from datetime import datetime
import cnlunar

# convert form simplified Chinese to traditional Chinese using:
# chinese_converter.to_traditional("简体中文")


def _to_traditional(text):
    return chinese_converter.to_traditional(text)


# cnlunar festival names (text before any '-') that are kept, mapped to the display name.
# Gregorian and mainland-only observances are left out because the Hong Kong feed covers them.
TRADITIONAL_FESTIVALS = {
    '春节': '春节', '元宵节': '元宵节', '清明节': '清明节', '端午节': '端午节',
    '中秋节': '中秋节', '重阳节': '重阳节', '七夕': '七夕节', '腊八节': '腊八节',
    '春龙节': '龍抬頭', '中元节': '中元节', '下元节': '下元节', '寒衣节': '寒衣節',
    '小年': '小年',
}


def _traditional_festivals(lunar):
    names = [lunar.get_legalHolidays(), lunar.get_otherLunarHolidays()]
    found = []
    for name in names:
        if not name:
            continue
        key = name.split('-')[0]
        if key in TRADITIONAL_FESTIVALS:
            found.append(_to_traditional(TRADITIONAL_FESTIVALS[key]))
    return found


def get_chinese_calendar_day(date):
    """Return the lunar, GZ, zodiac, festival and yi/ji fields for a date.

    Text is Traditional Chinese except 'astro', which keeps the simplified
    cnlunar name so it can be used as a lookup key.
    """
    lunar = cnlunar.Lunar(datetime(date.year, date.month, date.day, 9, 0, 0), godType='8char')
    return {
        'lunar_month': lunar.lunarMonth,
        'lunar_month_name': _to_traditional(lunar.lunarMonthCn.rstrip('大小')),
        'lunar_day': lunar.lunarDay,
        'lunar_day_name': _to_traditional(lunar.lunarDayCn),
        'solar_term': '' if lunar.todaySolarTerms == '无' else _to_traditional(lunar.todaySolarTerms),
        'gz_year': lunar.year8Char,
        'gz_month': lunar.month8Char,
        'gz_day': lunar.day8Char,
        'zodiac': _to_traditional(lunar.chineseYearZodiac),
        'astro': lunar.starZodiac,
        'festivals': _traditional_festivals(lunar),
        'yi': [_to_traditional(item) for item in lunar.goodThing],
        'ji': [_to_traditional(item) for item in lunar.badThing],
    }


def get_solar_terms(year):
    """Return the 24 solar terms of the year, ordered by date, as {'date': 'YYYY-MM-DD', 'zh': name}."""
    lunar = cnlunar.Lunar(datetime(year, 1, 5, 9, 0, 0), godType='8char')
    terms = sorted(lunar.thisYearSolarTermsDic.items(), key=lambda item: item[1])
    return [{'date': f'{year}-{month:02d}-{day:02d}', 'zh': _to_traditional(name)} for name, (month, day) in terms]
