import re
from decimal import Decimal

from ..i18n import UserError

NUMBER = r"[+-]?(?:[0-9]+(?:[.,'’\u00a0\u202f][0-9]+| [0-9]{3}(?![0-9]))*|[.,][0-9]+)"


def alternatives(values):
    return "|".join(re.escape(value) for value in sorted(values, key=len, reverse=True))


def parse_number(raw_str: str, decimal_pref: str = ".") -> Decimal:
    if decimal_pref not in (".", ","):
        raise UserError("decimal_invalid")
    raw = raw_str.strip()
    if len(raw) > 80 or not re.fullmatch(NUMBER, raw):
        raise UserError("number_invalid")
    integer, separator, fraction = raw.partition(decimal_pref)
    sign = integer[:1] if integer[:1] in ("+", "-") else ""
    integer = integer.removeprefix(sign)
    if (separator and not fraction.isascii()) or (separator and not fraction.isdigit()):
        raise UserError("fraction_invalid")
    group = "," if decimal_pref == "." else "."
    pieces = re.split(f"[{re.escape(group)} '’\u00a0\u202f]", integer)
    if len(pieces) > 1 and not (1 <= len(pieces[0]) <= 3 and all(len(p) == 3 for p in pieces[1:])):
        raise UserError("grouping_invalid")
    return Decimal(sign + ("".join(pieces) or "0") + ("." + fraction if separator else ""))


def parse_price_number(raw, decimal):
    if re.fullmatch(r"[+-]?[0-9]{1,2}(?:,[0-9]{2})+,[0-9]{3}(?:[.][0-9]+)?", raw):
        return parse_number(raw.replace(",", ""), ".")
    # Mixed separators identify the decimal mark by position.
    if "." in raw and "," in raw:
        decimal = "." if raw.rfind(".") > raw.rfind(",") else ","
    elif raw.count(decimal) > 1:
        decimal = "," if decimal == "." else "."
    try:
        return parse_number(raw, decimal)
    except ValueError:
        alternate = "," if decimal == "." else "."
        if raw.count(alternate) == 1 and decimal not in raw:
            return parse_number(raw, alternate)
        raise


SINGLE_SEPARATOR = re.compile(r"([+-]?[0-9]{1,3})([.,])([0-9]{3})")


def parse_context_number(raw, decimal):
    match = SINGLE_SEPARATOR.fullmatch(raw)
    if match:
        integer, _, fraction = match.groups()
        if int(integer) == 0:
            return Decimal(f"{integer}.{fraction}")
        return Decimal(integer + fraction)
    return parse_price_number(raw, decimal)
