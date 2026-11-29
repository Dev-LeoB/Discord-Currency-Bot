import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Mapping

from ..i18n import UserError
from .context import candidates, normalize, trigger_pattern, window
from .numbers import NUMBER, alternatives, parse_context_number, parse_price_number


@dataclass(frozen=True)
class Money:
    value: Decimal
    currency: str | None
    denomination: str | None = None
    regional_factors: Mapping[str, Decimal] | None = None
    count: Decimal | None = None

    def interpret(self, override=None):
        source = override or self.currency
        if self.regional_factors is None or self.count is None or override is None:
            return self.value, source
        if override in self.regional_factors:
            return self.count * self.regional_factors[override], source
        return self.value, source if self.currency else None


class CurrencyParser:
    def __init__(self, config):
        self.aliases = {
            normalize(alias): code
            for code, aliases in config["aliases"].items()
            for alias in [code, *aliases]
        }
        self.markers = {**self.aliases, **dict.fromkeys(normalize(s) for s in config["ambiguous"])}
        self.money_prefixes = {*self.markers, *(alias for names in config["aliases"].values() for alias in names)}
        self.multipliers = {normalize(key): Decimal(str(value)) for key, value in config["multipliers"].items()}
        self.regional = {}
        for code, items in config["regional_multipliers"].items():
            for term, factor in items.items():
                self.regional.setdefault(normalize(term), {})[code] = Decimal(str(factor))

        marker = alternatives(self.markers)
        self.standalone = {normalize(key) for key in config["standalone_multipliers"]}
        multiplier = alternatives(self.multipliers.keys() | self.regional.keys())
        self.triggers = trigger_pattern(config["verbs"])
        self.fillers = trigger_pattern(phrase for phrase in config["fillers"] if " " in phrase)
        prefix = alternatives(self.markers.keys() | self.regional.keys())
        self.prefix = re.compile(rf"(?<!\w)({prefix})[ \t]*[:,=]?[ \t]*$")
        self.suffix = re.compile(
            rf"(?:[ \t]*(?P<multiplier>{multiplier})(?!\w))?"
            rf"(?:[ \t]*(?(multiplier)(?:de[ \t]+)?)(?P<marker>{marker})(?!\w))?"
        )
        self.direct = re.compile(rf"(?P<number>{NUMBER})(?:\s*(?P<multiplier>{multiplier}))?", re.I)
        units = {normalize(unit) for unit in config.get("physical_units", [])}
        self.foreign_unit = re.compile(rf"[ \t]*(?:{alternatives(units)})(?!\w)") if units else None

    def parse_value(self, raw, decimal, currency=None):
        match = self.direct.fullmatch(normalize(raw.strip()))
        if match is None:
            raise UserError("amount_invalid")
        number = parse_price_number(match["number"], decimal)
        term = (match["multiplier"] or "").casefold()
        factors = self.regional.get(term)
        if factors is not None and currency not in factors:
            raise UserError("denomination_invalid", term=term)
        return number * (factors[currency] if factors is not None else self.multipliers.get(term, 1))

    def extract(self, text, currency=None, decimal="."):
        results = []
        suffix_consumed = False
        for match, before, after, has_previous, has_next in candidates(normalize(text)):
            prefix_match = None if suffix_consumed else self.prefix.search(before)
            prefix_term = prefix_match[1] if prefix_match else ""
            suffix_text = after.lstrip(" \t,") if not has_next else after
            suffix = self.suffix.match(suffix_text)
            term = suffix["multiplier"] or (prefix_term if prefix_term in self.regional else "")
            suffix_marker = suffix["marker"]
            if has_next and not suffix_text[suffix.end():].strip() and (prefix_match or suffix_marker == "$"):
                suffix_marker = None
            suffix_consumed = bool(suffix_marker and not suffix_text[suffix.end():].strip())
            factors = self.regional.get(term)
            marked = prefix_match or suffix_marker
            prior = window(self.fillers.sub("~", before), before=True, bounded=has_previous)
            following = window(self.fillers.sub("~", after), bounded=has_next)
            contextual = self.triggers.search(prior) or self.triggers.search(following)
            if not (marked or contextual or factors or term in self.standalone):
                continue
            if not marked:
                if self.foreign_unit and self.foreign_unit.match(after) and (not term or term == "m" and not contextual):
                    continue
                if not term and re.match(r"[\w/:]", after):
                    continue
            prefix_code = self.markers.get(prefix_term)
            explicit = self.markers.get(suffix_marker) or prefix_code
            raw = match[0]
            try:
                number = Decimal(1) if factors and raw.casefold() in ("un", "una") else parse_context_number(raw, decimal)
            except ValueError:
                continue
            if factors is None:
                results.append(Money(number * self.multipliers.get(term, 1), explicit or currency))
                continue
            source = explicit or (currency if currency in factors else None)
            if source is None and len(factors) == 1:
                source = next(iter(factors))
            if source not in factors:
                source = None
            value = number * factors[source] if source else number
            results.append(Money(value, source, term, factors, number))
        return results
