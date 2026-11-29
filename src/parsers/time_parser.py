import re
from dataclasses import dataclass
from ..i18n import UserError


@dataclass(frozen=True)
class TimeExpression:
    text: str
    clock: str
    zone: str | None
    day: str | None
    minute_adjustment: int = 0


DAY = r"pasado mañana|day after tomorrow|anteayer|day before yesterday|hoy|mañana|ayer|today|tomorrow|yesterday|[0-9]{4}-[0-9]{2}-[0-9]{2}"
MERIDIEM = r"[ap]\.?\s*m\.?|(?:de|por|en) la (?:mañana|tarde|noche)|de (?:la )?madrugada"
ZONE = r"(?i:UTC|GMT|[ECMP][SD]T|AST|JST|CET|CEST)|[A-Za-z_]+(?:/[A-Za-z_+-]+)+"
APPROX = r"tipo|about|around"
NAMED = {"mediodía": "12:00", "mediodia": "12:00", "noon": "12:00", "midnight": "00:00", "medianoche": "00:00"}
PATTERN = re.compile(
    rf"(?<![\w:.,+-])(?:(?P<before>(?i:{DAY}))\s+)?"
    rf"(?:(?:(?P<intro>(?i:son las?|a las?|at|como a las?|cerca de las?|alrededor de las?|a eso de las?|tipo las?))|(?i:{APPROX}))\s+)?"
    rf"(?:(?:(?i:al|el|la)\s+)?(?P<named>(?i:{'|'.join(NAMED)}))|"
    rf"(?P<hour>[0-9]{{1,2}})"
    rf"(?:(?::(?P<minute>[0-9]{{2}})|\s+(?P<fraction>(?i:y media|y cuarto|menos cuarto)))"
    rf"(?:[ \t]*(?P<period>(?i:{MERIDIEM})))?|"
    rf"[ \t]*(?P<period_only>(?i:{MERIDIEM}))|"
    rf"(?(intro)|(?!))))"
    rf"(?:[ \t]+(?P<zone>{ZONE}))?(?:[ \t]+(?P<after>(?i:{DAY})))?(?!\w|[:.,][0-9])"
)

FRACTIONS = {"y media": 30, "y cuarto": 15, "menos cuarto": -15}


def extract(text):
    results = []
    for match in PATTERN.finditer(text):
        adjustment = 0
        if match["named"]:
            clock = NAMED[match["named"].casefold()]
        else:
            clock = f"{match['hour']}:{match['minute'] or '00'}"
            if match["fraction"]:
                adjustment = FRACTIONS[match["fraction"].casefold()]
            period = match["period"] or match["period_only"]
            if period:
                period = re.sub(r"^(?:en|por) ", "de ", period.casefold())
                clock += f" {period}"
        results.append(TimeExpression(
            match[0], clock, match["zone"], match["before"] or match["after"], adjustment,
        ))
    return results


def parse_input(text):
    raw = text.strip()
    matches = extract(raw)
    if len(matches) == 1 and matches[0].text == raw:
        return matches[0]
    if re.fullmatch(r"[0-9]{1,2}", raw):
        return TimeExpression(raw, raw, None, None)
    raise UserError("time_input")
