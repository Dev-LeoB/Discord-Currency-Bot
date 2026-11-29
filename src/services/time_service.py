import re
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import dateparser

from ..i18n import EN, UserError


ZONE_HOURS = {
    "UTC": 0, "GMT": 0, "EST": -5, "EDT": -4, "CST": -6, "CDT": -5,
    "MST": -7, "MDT": -6, "PST": -8, "PDT": -7, "AST": -4, "JST": 9,
    "CET": 1, "CEST": 2,
}
DAY_OFFSETS = {
    "hoy": 0, "today": 0, "mañana": 1, "tomorrow": 1, "ayer": -1, "yesterday": -1,
    "pasado mañana": 2, "day after tomorrow": 2, "anteayer": -2, "day before yesterday": -2,
}


def resolve(expression, fallback, reference):
    try:
        if expression.zone and expression.zone.upper() in ZONE_HOURS:
            origin = timezone(timedelta(hours=ZONE_HOURS[expression.zone.upper()]))
        else:
            name = expression.zone or fallback
            if not name:
                raise UserError("time_missing_zone")
            origin = ZoneInfo(name)
    except ZoneInfoNotFoundError as exc:
        raise UserError("time_unknown_zone") from exc

    local_reference = reference.astimezone(origin)
    clock = expression.clock.casefold()
    meridiem = re.search(r"[a-záñ]", clock)
    if meridiem:
        suffix = clock[meridiem.start():]
        if suffix.startswith("de "):
            hour = int(clock[:meridiem.start()].strip().split(":")[0])
            afternoon = suffix.endswith("tarde") or (suffix.endswith("noche") and hour != 12)
            suffix = "pm" if afternoon else "am"
        else:
            suffix = re.sub(r"[.\s]", "", suffix)
        clock = clock[:meridiem.start()].strip() + " " + suffix
    elif ":" not in clock:
        clock += ":00"
    parts = re.fullmatch(r"([0-9]{1,2})(?::([0-9]{2}))?(?: (am|pm))?", clock)
    if (
        not parts
        or int(parts[1]) > (12 if meridiem else 23)
        or (meridiem and int(parts[1]) == 0)
        or int(parts[2] or 0) > 59
    ):
        raise UserError("time_invalid")
    parsed = dateparser.parse(clock, languages=["en", "es"], settings={"RELATIVE_BASE": local_reference.replace(tzinfo=None)})
    if parsed is None:
        raise UserError("time_invalid")
    day = (expression.day or "today").casefold()
    try:
        local_day = (
            local_reference.date() + timedelta(days=DAY_OFFSETS[day])
            if day in DAY_OFFSETS else date.fromisoformat(day)
        )
    except ValueError as exc:
        raise UserError("time_date_invalid") from exc
    naive = datetime.combine(local_day, parsed.time()) + timedelta(minutes=expression.minute_adjustment)
    first = naive.replace(tzinfo=origin)
    second = naive.replace(tzinfo=origin, fold=1)
    candidates = [
        when for when in (first, second)
        if when.astimezone(timezone.utc).astimezone(origin).replace(tzinfo=None) == naive
    ]
    if not candidates:
        raise UserError("time_gap")
    if len(candidates) == 2 and first.utcoffset() != second.utcoffset():
        raise UserError("time_fold")
    return candidates[0]


def format_time(expression, origin, target=None, text=EN):
    result = f"{expression.text} ({origin.tzname()}) → <t:{int(origin.timestamp())}:t> ({text('time_local')})"
    if target:
        result += f" · {origin.astimezone(ZoneInfo(target)):%Y-%m-%d %H:%M %Z}"
    return result
