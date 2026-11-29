import re
from datetime import timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from ..i18n import UserError


ZONE_HOURS = {
    "UTC": 0, "GMT": 0, "EST": -5, "EDT": -4, "CST": -6, "CDT": -5,
    "MST": -7, "MDT": -6, "PST": -8, "PDT": -7, "AST": -4, "JST": 9,
    "CET": 1, "CEST": 2,
}
OFFSET = r"(?:(?i:UTC|GMT)\s*)?[+-][0-9]{1,2}(?::[0-9]{2})?"
ZONE = rf"(?:{OFFSET}|(?i:{'|'.join(ZONE_HOURS)})|[A-Za-z_]+(?:/[A-Za-z0-9_+-]+)+)"
OFFSET_PARTS = re.compile(r"(?:(?:UTC|GMT)\s*)?([+-])([0-9]{1,2})(?::([0-9]{2}))?", re.I)


def parse_zone(name):
    name = name.strip()
    upper = name.upper()
    if upper in ZONE_HOURS:
        return timezone(timedelta(hours=ZONE_HOURS[upper]), upper)
    offset = OFFSET_PARTS.fullmatch(name)
    if offset:
        sign, hours, minutes = offset.groups()
        hours, minutes = int(hours), int(minutes or 0)
        if hours > 23 or minutes > 59:
            raise UserError("time_offset_invalid")
        total_minutes = hours * 60 + minutes
        return timezone(timedelta(minutes=-total_minutes if sign == "-" else total_minutes))
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise UserError("time_unknown_zone") from exc
