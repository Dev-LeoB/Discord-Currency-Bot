import discord
from discord import app_commands
from discord.ext import commands

from ..i18n import EN, UserError
from ..parsers.currency_parser import Money
from ..ui.views import ResultView
from .context_menus import read_recent
from .profile_cog import choices


class CurrencyCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def codes(self, interaction: discord.Interaction, current: str):
        return choices(self.bot.currency_config["aliases"], current)

    def amount(self, value, code):
        digits = 0 if code in self.bot.currency_config["zero_decimals"] else 2
        return f"{value:,.{digits}f}" if digits else f"{value:,.0f}"

    async def respond(self, interaction, amounts, target, text):
        rates = await self.bot.currency_service.get_rates()
        convert = self.bot.currency_service.convert

        def render(override, destination):
            if destination.lower() not in rates:
                return [text("rate_destination", code=destination)], False
            lines = []
            missing = False
            for amount in amounts:
                value, source = amount.interpret(override)
                if source and source.lower() not in rates:
                    lines.append(text("rate_source", code=source))
                    missing = True
                    continue
                if not source:
                    if amount.regional_factors:
                        options = ", ".join(amount.regional_factors)
                        lines.append(text("regional_source_required", amount=f"{amount.count:f}", term=amount.denomination, options=options))
                    else:
                        lines.append(text("source_required", amount=f"{value:f}"))
                    missing = True
                    continue
                result = convert(value, source, destination, rates)
                formatted = f"{self.amount(value, source)} {source} → {self.amount(result, destination)} {destination}"
                if "USD" not in (source, destination) and "usd" in rates:
                    usd = convert(value, source, "USD", rates)
                    formatted += f" ({self.amount(usd, 'USD')} USD)"
                lines.append(formatted)
            if missing:
                lines.append(text("change_hint"))
            return lines, not missing

        lines, publishable = render(None, target)
        await ResultView(
            interaction.user.id, lines, render, tuple(self.bot.currency_config["aliases"]), publishable, target, text=text,
        ).send(interaction)

    @app_commands.command(name="currency", description=EN("currency_desc"))
    @app_commands.autocomplete(source=codes, target=codes)
    async def currency(self, interaction: discord.Interaction, amount: str, source: str, target: str):
        await interaction.response.defer(ephemeral=True)
        source, target = source.upper(), target.upper()
        codes = self.bot.currency_config["aliases"]
        if source not in codes or target not in codes:
            raise UserError("currency_invalid")
        profile = await self.bot.db.get(interaction.user.id)
        value = self.bot.currency_parser.parse_value(amount, profile.decimal_separator if profile else ".", source)
        await self.respond(interaction, [Money(value, source)], target, await self.bot.text_for(interaction))

    @app_commands.command(name="read-currency", description=EN("read_currency_desc"))
    async def read(self, interaction: discord.Interaction):
        await read_recent(self.bot, interaction, "currency")
