from decimal import Decimal
from unittest import TestCase

from src.config_loader import load_config, read_config
from src.i18n import MESSAGES, Text, UserError
from src.parsers.currency_parser import CurrencyParser
from src.parsers.time_parser import extract, parse_input
from src.parsers.unit_parser import UnitParser


class CurrencySlangTests(TestCase):
    @classmethod
    def setUpClass(cls):
        currencies, _, units = load_config()
        physical_units = [alias for code, unit in units.items() for alias in [code, *unit["aliases"]]]
        cls.parser = CurrencyParser({**currencies, "physical_units": physical_units})

    def test_price_context_with_multiple_fillers_and_decimal_comma(self):
        prices = self.parser.extract("me costo como 50k y me cobraron casi unos 12,5k", "CLP", ",")
        self.assertEqual([price.interpret() for price in prices], [(50000, "CLP"), (12500, "CLP")])

    def test_examples_with_plural_verbs_and_misspelled_dollars(self):
        cases = [
            ("valen como 90k cada uno", 90000, "CLP"),
            ("valia como 20 dollares", 20, "USD"),
            ("valía como 20 dolares", 20, "USD"),
            ("me costo como 100clp", 100, "CLP"),
            ("me costaron, más o menos, 90 mil de pesos mexicanos", 90000, "MXN"),
        ]
        for text, amount, source in cases:
            with self.subTest(text=text):
                price, = self.parser.extract(text, "CLP")
                self.assertEqual(price.interpret(), (amount, source))

    def test_decimal_fallback_preserves_valid_preferred_grouping(self):
        comma, grouped = self.parser.extract("20,50 USD y 1,250 USD", "CLP")
        self.assertEqual(comma.interpret(), (Decimal("20.50"), "USD"))
        self.assertEqual(grouped.interpret(), (1250, "USD"))

    def test_explicit_currency_overrides_the_author_profile(self):
        cases = [
            ("RD$90", "DOP"), ("90 pesos colombianos", "COP"),
            ("R$90", "BRL"), ("90 euros", "EUR"), ("90 dólares canadienses", "CAD"),
        ]
        for text, source in cases:
            with self.subTest(text=text):
                price, = self.parser.extract(text, "CLP")
                self.assertEqual(price.interpret(), (90, source))

    def test_shared_denomination_uses_profile_and_selected_origin(self):
        chilean, = self.parser.extract("me costó una luca", "CLP")
        peruvian, = self.parser.extract("me costó una luca", "PEN")
        ambiguous, = self.parser.extract("una luca")
        self.assertEqual(chilean.interpret(), (1000, "CLP"))
        self.assertEqual(peruvian.interpret(), (1, "PEN"))
        self.assertEqual(chilean.interpret("PEN"), (1, "PEN"))
        self.assertEqual(ambiguous.interpret(), (1, None))
        self.assertEqual(ambiguous.interpret("CLP"), (1000, "CLP"))
        self.assertEqual(ambiguous.interpret("USD"), (1, None))

    def test_regional_denominations_and_aliases(self):
        cases = [
            ("3 quinas", 1500, "CLP"), ("2 morlacos", 2, "CLP"),
            ("2 papeletas", 2000, "DOP"), ("3 cheles", 3, "DOP"),
            ("un tostón", 50, "MXN"), ("10 varos", 10, "MXN"),
            ("una china", Decimal("0.50"), "PEN"), ("2 lucrecias", 2, "PEN"),
            ("2 chocas", Decimal("0.50"), "GTQ"), ("2 varas", 2, "GTQ"),
            ("2 palos verdes", 2000000, "USD"), ("5 bucks", 5, "USD"),
        ]
        for text, amount, source in cases:
            with self.subTest(text=text):
                price, = self.parser.extract(text)
                self.assertEqual(price.interpret(), (amount, source))

    def test_calculator_uses_selected_currency(self):
        self.assertEqual(self.parser.parse_value("2 lucas", ".", "CLP"), 2000)
        self.assertEqual(self.parser.parse_value("2 lucas", ".", "PEN"), 2)

    def test_ignores_physical_measurements_and_bare_multipliers(self):
        self.assertFalse(self.parser.extract("tiene 50k seguidores y cuesta 5 pies"))


class ColloquialTimeTests(TestCase):
    def test_fractions_and_dayparts(self):
        first, second = extract("tipo 8 y media de la noche, o a eso de las 9 menos cuarto")
        self.assertEqual((first.clock, first.minute_adjustment), ("8:00 de la noche", 30))
        self.assertEqual((second.clock, second.minute_adjustment), ("9:00", -15))

    def test_relative_day_and_named_hour(self):
        expression = parse_input("pasado mañana al mediodía UTC")
        self.assertEqual((expression.day, expression.clock, expression.zone), ("pasado mañana", "12:00", "UTC"))

    def test_standard_hours_and_bare_colloquial_hour(self):
        times = extract("a las 20:00 utc, at 2pm, son las 8 para mí")
        self.assertEqual([expression.clock for expression in times], ["20:00", "2:00 pm", "8:00"])
        self.assertFalse(extract("me costo como 50k"))


class BidirectionalParserTests(TestCase):
    @classmethod
    def setUpClass(cls):
        currencies, _, units = load_config()
        physical_units = [alias for code, unit in units.items() for alias in [code, *unit["aliases"]]]
        cls.currency = CurrencyParser({**currencies, "physical_units": physical_units})
        cls.units = UnitParser(units, cls.currency.money_prefixes, read_config("measurement_context"))

    def test_inverted_prices_and_separate_amounts(self):
        prices = self.currency.extract("Compré 2 juegos y 100k me costo. USD: 20 y 30 DOP.", "CLP")
        self.assertEqual([price.interpret() for price in prices], [(100000, "CLP"), (20, "USD"), (30, "DOP")])
        denomination, = self.currency.extract("lucas: 5", "CLP")
        self.assertEqual(denomination.interpret(), (5000, "CLP"))
        prices = self.currency.extract("Compré 2 juegos, me costo 100k", "CLP")
        self.assertEqual([price.interpret() for price in prices], [(100000, "CLP")])

    def test_explicit_and_inferred_measurements(self):
        results = self.units.measurements('16.5, me mide, la tula. kg: 5 y 6".')
        self.assertEqual(
            [(result.value, result.unit, result.inferred) for result in results],
            [(Decimal("16.5"), "cm", True), (5, "kg", False), (6, "in", False)],
        )

    def test_domains_are_isolated_across_clauses(self):
        message = "mide 16.5, cuesta 100k"
        self.assertEqual(self.units.extract(message), [(Decimal("16.5"), "cm")])
        self.assertEqual([price.interpret() for price in self.currency.extract(message, "CLP")], [(100000, "CLP")])

    def test_grouping_and_zero_fraction_in_chat(self):
        self.assertEqual(self.units.extract("pesa 0.500", ","), [(Decimal("0.500"), "kg")])
        price, = self.currency.extract("10.000 CLP", "CLP")
        self.assertEqual(price.interpret(), (10000, "CLP"))

    def test_catalogs_share_keys_and_localize_errors(self):
        self.assertEqual(MESSAGES["en"].keys(), MESSAGES["es"].keys())
        error = UserError("time_invalid")
        self.assertEqual(error.localize(Text()), "Invalid time.")
        self.assertEqual(error.localize(Text("es")), "Hora inválida.")


class TimeZoneTests(TestCase):
    def test_fixed_offsets_and_iana_zones(self):
        from datetime import timedelta
        from src.services.time_zones import parse_zone

        self.assertEqual(parse_zone("UTC").utcoffset(None), timedelta())
        self.assertEqual(parse_zone("-4").utcoffset(None), timedelta(hours=-4))
        self.assertEqual(parse_zone("UTC+05:30").utcoffset(None), timedelta(hours=5, minutes=30))
        self.assertEqual(parse_zone("America/Argentina/Buenos_Aires").key, "America/Argentina/Buenos_Aires")
        with self.assertRaises(UserError):
            parse_zone("-24")
        with self.assertRaises(UserError):
            parse_zone("+05:60")

    def test_input_with_explicit_offsets(self):
        self.assertEqual(parse_input("14:00 -4").zone, "-4")
        self.assertEqual(parse_input("14:00 UTC+05:30").zone, "UTC+05:30")
        self.assertEqual(parse_input("14:00 UTC").zone, "UTC")
