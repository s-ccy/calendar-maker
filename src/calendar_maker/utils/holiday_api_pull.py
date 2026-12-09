import requests
import json
from datetime import datetime

def get_hong_kong_holidays(year, lang='tc'):
    # Fetch Hong Kong public holidays for the given year
    # url for Traditional Chinese Calendar json file: https://res.data.gov.hk/api/get-download-file?name=https%3A%2F%2Fwww.1823.gov.hk%2Fcommon%2Fical%2Ftc.json
    # url for English Calendar json file: https://res.data.gov.hk/api/get-download-file?name=https%3A%2F%2Fwww.1823.gov.hk%2Fcommon%2Fical%2Fen.json
    # url for Simplified Chinese Calendar json file: https://res.data.gov.hk/api/get-download-file?name=https%3A%2F%2Fwww.1823.gov.hk%2Fcommon%2Fical%2Fsc.json
    if lang == 'tc':
        url = 'https://res.data.gov.hk/api/get-download-file?name=https%3A%2F%2Fwww.1823.gov.hk%2Fcommon%2Fical%2Ftc.json'
    elif lang == 'en':
        url = 'https://res.data.gov.hk/api/get-download-file?name=https%3A%2F%2Fwww.1823.gov.hk%2Fcommon%2Fical%2Fen.json'
    elif lang == 'sc':
        url = 'https://res.data.gov.hk/api/get-download-file?name=https%3A%2F%2Fwww.1823.gov.hk%2Fcommon%2Fical%2Fsc.json'
    else:
        raise ValueError("Invalid language code. Use 'tc', 'en', or 'sc'.")

    response = requests.get(url)
    response.raise_for_status()
    holidays = response.json()
    # extract the list of events for the relevant year
    events = holidays.get('vcalendar', [])[0].get('vevent', [])
    return [event for event in events if event['dtstart'][0].startswith(str(year))]


def get_hong_kong_bilingual_holidays(year):
    """Return {date: [{'tc': name, 'en': name}, ...]} for Hong Kong public holidays in the given year.

    The tc and en feeds are paired by uid.
    """
    en_names = {event["uid"]: event.get("summary", "") for event in get_hong_kong_holidays(year, "en")}
    holidays = {}
    for event in get_hong_kong_holidays(year, "tc"):
        day = datetime.strptime(event["dtstart"][0], "%Y%m%d").date()
        holidays.setdefault(day, []).append({"tc": event.get("summary", ""), "en": en_names.get(event["uid"], "")})
    return holidays


def get_uk_holidays(year):
    """Return {date: [English holiday title, ...]} for England and Wales bank holidays in the given year."""
    response = requests.get("https://www.gov.uk/bank-holidays.json", timeout=30)
    response.raise_for_status()
    events = response.json()["england-and-wales"]["events"]
    holidays = {}
    for event in events:
        day = datetime.strptime(event["date"], "%Y-%m-%d").date()
        if day.year == year:
            holidays.setdefault(day, []).append(event["title"])
    return holidays

