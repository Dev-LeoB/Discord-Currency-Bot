import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal
from typing import Mapping

from ..i18n import UserError
from .context import candidates, normalize, trigger_pattern, window
from .currency_words import CurrencyWords, numeric_text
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

        self.words = CurrencyWords(config, self.markers, self.regional)
        marker = alternatives(self.markers)
        self.standalone = {normalize(key) for key in config["standalone_multipliers"]}
        multiplier = alternatives(self.multipliers.keys() | self.regional.keys())
        self.triggers = trigger_pattern(config["verbs"])
        self.payment_phrase = trigger_pattern(config["payment_phrases"])
        self.fillers = trigger_pattern(phrase for phrase in config["fillers"] if " " in phrase)
        prefix = alternatives(self.markers.keys() | self.regional.keys())
        self.prefix = re.compile(rf"(?<!\w)({prefix})[ \t]*[:,=]?[ \t]*$")
        symbols = alternatives(key for key in self.markers if len(key) == 1 and unicodedata.category(key) == "Sc")
        compact = alternatives(config["compact_markers"])
        self.symbol = re.compile(rf"({symbols})$")
        self.compact = re.compile(rf"^({compact})")
        self.suffix = re.compile(
            rf"(?:[ \t]*(?P<multiplier>{multiplier})(?=\W|$|{compact}|(?:{marker})(?!\w)))?"
            rf"(?:[ \t]*(?(multiplier)(?:de[ \t]+)?)(?P<marker>{marker})(?!\w))?"
        )
        self.direct = re.compile(rf"(?P<number>{NUMBER})(?:\s*(?P<multiplier>{multiplier}))?", re.I)
        units = {normalize(unit) for unit in config.get("physical_units", [])}
        self.foreign_unit = re.compile(rf"[ \t]*(?:{alternatives(units)})(?!\w)") if units else None

    def parse_value(self, raw, decimal, currency=None):
        match = self.direct.fullmatch(normalize(numeric_text(raw.strip())))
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
        for match, before, after, has_previous, has_next in candidates(self.words.prepare(text)):
            prefix_match = None if suffix_consumed else (self.prefix.search(before) or self.symbol.search(before))
            prefix_term = prefix_match[1] if prefix_match else ""
            suffix_text = after.lstrip(" \t,") if not has_next else after
            suffix = self.suffix.match(suffix_text)
            term = suffix["multiplier"] or (prefix_term if prefix_term in self.regional else "")
            suffix_marker = suffix["marker"]
            rest = suffix_text[suffix.end("multiplier"):] if suffix["multiplier"] else suffix_text
            compact = self.compact.match(rest.lstrip())
            if compact and not suffix_marker:
                suffix_marker = compact[1]
            local_name = self.words.adjacent_name(rest)
            if local_name and len(local_name) > len(suffix_marker or ""):
                suffix_marker = local_name
            if not suffix_consumed:
                name = self.words.adjacent_name(before, before=True)
                if name and len(name) > len(prefix_term):
                    prefix_term = name
            ends_segment = rest.strip(" \t,.:=") == suffix_marker
            if has_next and ends_segment and (prefix_term or suffix_marker == "$"):
                suffix_marker = None
            suffix_consumed = bool(suffix_marker and ends_segment)
            factors = self.regional.get(term)
            marked = prefix_term or suffix_marker
            corrected = None
            if not marked and not term:
                corrections = {self.words.correction(after), self.words.correction(before, before=True)}
                corrections.discard(None)
                if len(corrections) == 1:
                    corrected = corrections.pop()
            prior = window(self.fillers.sub("~", before), before=True, bounded=has_previous)
            following = window(self.fillers.sub("~", after), bounded=has_next)
            contextual = self.triggers.search(prior) or self.triggers.search(following)
            if not (marked or corrected or contextual or factors or term in self.standalone):
                continue
            if not marked:
                unit = self.foreign_unit and self.foreign_unit.match(after)
                if unit and not term and not self.payment_phrase.match(after.lstrip()):
                    continue
                if not term and not corrected and re.match(r"[\w/:]", after):
                    continue
            prefix_code = self.markers.get(prefix_term) or self.words.names.get(prefix_term)
            explicit = self.markers.get(suffix_marker) or self.words.names.get(suffix_marker) or prefix_code or corrected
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
