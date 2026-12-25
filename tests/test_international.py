import sqlite3
from pathlib import Path
from string import Formatter
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import AsyncMock

import discord

from src.cogs.context_menus import process_message
from src.config_loader import load_config
from src.database import Database, Profile
from src.i18n import LANGUAGES, MESSAGES, Text
from src.main import UtilityBot
from src.parsers.currency_parser import CurrencyParser
from src.parsers.message_text import message_fragments
from src.ui.views import CurrencyOptions, ResultView


class InternationalParserTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.config, cls.locations, units = load_config()
        cls.parser = CurrencyParser(cls.config)

    def test_all_iso_codes_in_both_positions(self):
        for code in self.config["aliases"]:
            for sample in (f"{code} 12", f"12 {code}"):
                with self.subTest(sample=sample):
                    amount, = self.parser.extract(sample, "CLP")
                    self.assertEqual(amount.interpret(), (12, code))

    def test_international_names_digits_and_symbols(self):
        for sample, expected in [
            ("価格は￥３,０００です", (3000, "JPY")), ("1万円", (10000, "JPY")),
            ("50ドル", (50, "USD")), ("4만원입니다", (40000, "KRW")),
            ("₹1,23,456", (123456, "INR")), ("1.234,50 €", (1234.5, "EUR")),
            ("5000원입니다", (5000, "KRW")), ("١٥٠ ريال سعودي", (150, "SAR")),
            ("₹१,२००", (1200, "INR")), ("价格是120元", (120, "CNY")),
            ("20 dollar canadien", (20, "CAD")), ("15 pesos mexicanos", (15, "MXN")),
            ("500 рублей", (500, "RUB")), ("12 zł", (12, "PLN")),
            ("coûte 30", (30, "EUR")), ("hat 12 gekostet", (12, "EUR")),
        ]:
            with self.subTest(sample=sample):
                amount, = self.parser.extract(sample, "EUR")
                self.assertEqual(amount.interpret(), expected)

    def test_only_conservative_corrections(self):
        self.assertEqual(self.parser.extract("15 dolalrs")[0].currency, "USD")
        for sample in ["try 5", "all 10", "12 uxd", "12 kg", "20 followers", "1234567890"]:
            self.assertFalse(self.parser.extract(sample), sample)

    def test_only_visible_embed_text(self):
        embed = discord.Embed(
            title="￥2,000", description="Visit https://evil.invalid/price/300USD",
            url="https://127.0.0.1/300JPY",
        )
        embed.add_field(name="Offer", value="20 USD")
        message = SimpleNamespace(content="https://x.com/status/12345678", embeds=[embed, embed])
        amounts = [item.interpret() for part in message_fragments(message) for item in self.parser.extract(part)]
        self.assertEqual(amounts, [(2000, "JPY"), (20, "USD")])

    def test_localized_placeholders(self):
        def fields(template):
            return {key for _, key, _, _ in Formatter().parse(template) if key}

        for language in LANGUAGES:
            for key, template in MESSAGES["en"].items():
                if key.endswith("_desc") or key.startswith(("menu_", "language_e", "decimal_")) or key == "time_zone_option":
                    continue
                self.assertEqual(fields(MESSAGES[language][key]), fields(template), (language, key))


class BotIntegrationTests(IsolatedAsyncioTestCase):
    async def test_existing_preferences_survive_migration_and_restart(self):
        with TemporaryDirectory() as directory:
            db = Database(Path(directory) / "test.db")
            with sqlite3.connect(db.path) as connection:
                connection.execute("""
                    CREATE TABLE preferences (
                        user_id INTEGER PRIMARY KEY,
                        language TEXT NOT NULL CHECK(language IN ('en', 'es'))
                    )
                """)
                connection.execute("INSERT INTO preferences VALUES (1, 'es')")
            connection.close()
            await db.initialize()
            await db.save_language(2, "ja")
            await db.initialize()
            self.assertEqual(await db.language(1), "es")
            self.assertEqual(await db.language(2), "ja")
            self.assertEqual(await db.language(3), "en")

    async def test_preview_to_private_response_and_currency_switch(self):
        with TemporaryDirectory() as directory:
            async with UtilityBot(None) as bot:
                bot.db.path = Path(directory) / "test.db"
                bot.tree.sync = AsyncMock(return_value=[])
                await bot.setup_hook()
                await bot.db.save(Profile(1, "Chile", "Santiago", "CLP", "America/Santiago", "."))
                rates = bot.currency_service.validate({"clp": 900, "jpy": 150, "usd": 1})
                bot.currency_service.get_rates = AsyncMock(return_value=rates)
                interaction = SimpleNamespace(
                    user=SimpleNamespace(id=1), followup=AsyncMock(), edit_original_response=AsyncMock(),
                )
                message = SimpleNamespace(
                    author=SimpleNamespace(id=2), content="https://x.com/example/status/1234",
                    embeds=[discord.Embed(description="本日限定で1,500円です")],
                )
                self.assertTrue(await process_message(bot, interaction, message, "currency", Text("es")))
                response = interaction.followup.send.await_args
                self.assertTrue(response.kwargs["ephemeral"])
                self.assertIn("1,500 JPY → 9,000 CLP", response.args[0])
                view = response.kwargs["view"]
                await view.recalculate(interaction, {"target": "USD"})
                self.assertEqual(view.lines, ["1,500 JPY → 10.00 USD"])

    async def test_discord_registration_and_all_currency_pages(self):
        with TemporaryDirectory() as directory:
            async with UtilityBot(None) as bot:
                bot.db.path = Path(directory) / "test.db"
                bot.tree.sync = AsyncMock(return_value=[])
                await bot.setup_hook()
                preferences = bot.tree.get_command("preferences")
                self.assertEqual({c.value for c in preferences.parameters[0].choices}, set(LANGUAGES))
                codes = tuple(bot.currency_config["aliases"])
                result = ResultView(1, ["12"], lambda *_: (["12"], True), codes, target="EUR", text=Text("ja"))
                picker = CurrencyOptions(result, None)
                seen = set()
                for page in range((len(codes) + 23) // 24):
                    picker.page = page
                    picker.show_page()
                    self.assertLessEqual(len(picker.to_components()), 5)
                    for item in picker.children:
                        if isinstance(item, discord.ui.Select):
                            self.assertLessEqual(len(item.options), 25)
                            seen.update(option.value for option in item.options if option.value != "auto")
                self.assertEqual(seen, set(codes))
