import json
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo


def read_config(name, directory=Path("config")):
    with (directory / f"{name}.json").open(encoding="utf-8") as handle:
        return json.load(handle)


def load_config(directory=Path("config")):
    currencies = read_config("currencies", directory)
    locations = read_config("locations", directory)
    units = read_config("units", directory)
    codes = currencies["aliases"]
    if not codes or currencies["default_target"] not in codes:
        raise ValueError("Configura al menos una divisa y un destino predeterminado válido.")
    aliases = [alias.casefold() for code, names in codes.items() for alias in [code, *names]]
    markers = [marker.casefold() for marker in currencies["ambiguous"]]
    regional = currencies["regional_multipliers"]
    denominations = [currencies["multipliers"], *regional.values()]
    terms = [term for group in denominations for term in group]
    factors = [Decimal(str(value)) for group in denominations for value in group.values()]
    if (
        len(set(aliases)) != len(aliases)
        or set(aliases) & set(markers)
        or not regional.keys() <= codes.keys()
        or not currencies["fillers"]
        or not all(aliases + markers + currencies["verbs"] + currencies["fillers"] + terms)
        or not all(factor.is_finite() and factor > 0 for factor in factors)
    ):
        raise ValueError("La configuración de alias y multiplicadores monetarios no es válida.")
    if not set(currencies["standalone_multipliers"]) <= set(currencies["multipliers"]):
        raise ValueError("Los multiplicadores independientes deben estar definidos.")
    if not locations or not units:
        raise ValueError("Configura al menos un país y una unidad.")
    for country, cities in locations.items():
        if not cities:
            raise ValueError(f"No hay ciudades configuradas para {country}.")
        for city in cities.values():
            if city["currency"] not in codes:
                raise ValueError(f"Divisa sin configurar: {city['currency']}")
            ZoneInfo(city["timezone"])
    for code, unit in units.items():
        target = units[unit["target"]]
        factor = Decimal(unit["factor"])
        divisor = Decimal(unit.get("divisor", "1"))
        offset = Decimal(unit.get("offset", "0"))
        if (
            target["category"] != unit["category"] or not offset.is_finite()
            or not all(value.is_finite() and value > 0 for value in (factor, divisor))
        ):
            raise ValueError(f"Configuración de unidad inválida: {code}")
    currencies["names"] = read_config("currency_names", directory)
    currencies["labels"] = read_config("currency_labels", directory)
    return currencies, locations, units
