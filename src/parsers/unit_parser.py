import re
from dataclasses import dataclass
from decimal import Decimal

from .context import candidates, normalize, trigger_pattern, window
from .numbers import alternatives, parse_context_number


@dataclass(frozen=True)
class Measurement:
    value: Decimal
    unit: str
    inferred: bool = False


class UnitParser:
    def __init__(self, units, money_prefixes=(), context=None):
        self.aliases = {
            normalize(alias): code for code, unit in units.items()
            for alias in [code, *unit["aliases"]]
        }
        aliases = alternatives(self.aliases)
        self.prefix = re.compile(rf"(?<!\w)({aliases})[ \t]*[:,=]?[ \t]*$")
        self.suffix = re.compile(rf"[ \t]*({aliases})(?!\w)")
        money = alternatives({normalize(prefix) for prefix in money_prefixes})
        self.money_prefix = re.compile(rf"(?<!\w)(?:{money})\s*$") if money else None
        self.money_suffix = re.compile(rf"\s*(?:{money})(?!\w)") if money else None
        self.triggers = {code: trigger_pattern(terms) for code, terms in (context or {}).items()}

    def extract(self, text, decimal="."):
        return [(match.value, match.unit) for match in self.measurements(text, decimal)]

    def measurements(self, text, decimal="."):
        results = []
        suffix_consumed = False
        for match, before, after, has_previous, has_next in candidates(normalize(text)):
            prefix = None if suffix_consumed else self.prefix.search(before)
            suffix_text = after.lstrip(" \t,") if not has_next else after
            suffix = self.suffix.match(suffix_text)
            if suffix and prefix and has_next and not suffix_text[suffix.end():].strip():
                suffix = None
            suffix_consumed = bool(suffix and not suffix_text[suffix.end():].strip())
            if ((self.money_prefix and self.money_prefix.search(before))
                or (self.money_suffix and self.money_suffix.match(after))):
                continue
            explicit = suffix or prefix
            if explicit:
                code = self.aliases[explicit[1]]
            else:
                if re.match(r"[\w/:]", after):
                    continue
                nearby = (window(before, before=True, bounded=has_previous), window(after, bounded=has_next))
                inferred = [code for code, trigger in self.triggers.items() if any(map(trigger.search, nearby))]
                if len(inferred) != 1:
                    continue
                code = inferred[0]
            try:
                results.append(Measurement(parse_context_number(match[0], decimal), code, not explicit))
            except ValueError:
                continue
        return results
