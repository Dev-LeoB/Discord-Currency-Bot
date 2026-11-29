import discord
from discord import app_commands
from discord.ext import commands

from ..i18n import EN, UserError
from ..parsers.context import normalize
from ..parsers.numbers import parse_price_number
from ..services.unit_service import convert, format_measurement
from ..ui.views import ResultView
from .context_menus import read_recent
from .profile_cog import choices


class UnitCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def sources(self, interaction: discord.Interaction, current: str):
        return choices(self.bot.units, current)

    async def targets(self, interaction: discord.Interaction, current: str):
        code = self.bot.unit_parser.aliases.get(normalize(getattr(interaction.namespace, "source", None) or ""))
        if code is None:
            return []
        category = self.bot.units[code]["category"]
        return choices((name for name, unit in self.bot.units.items() if unit["category"] == category), current)

    def line(self, value, source, target):
        result = convert(value, source, target, self.bot.units)
        return f"{format_measurement(value)} {source} → {format_measurement(result)} {target}"

    async def respond(self, interaction, measurements, text):
        def render(swapped=False):
            lines = []
            for measurement in measurements:
                source = measurement.unit
                target = self.bot.units[source]["target"]
                if swapped and measurement.inferred:
                    source, target = target, source
                line = self.line(measurement.value, source, target)
                if measurement.inferred:
                    line += " · " + text("assumed_unit", unit=source)
                lines.append(line)
            return lines

        renderer = render if any(measurement.inferred for measurement in measurements) else None
        await ResultView(
            interaction.user.id, render(), text=text, measurement_renderer=renderer,
        ).send(interaction)

    @app_commands.command(name="measure", description=EN("measure_desc"))
    @app_commands.autocomplete(source=sources, target=targets)
    async def unit(self, interaction: discord.Interaction, amount: str, source: str, target: str):
        await interaction.response.defer(ephemeral=True)
        aliases = self.bot.unit_parser.aliases
        source, target = aliases.get(normalize(source)), aliases.get(normalize(target))
        if source is None or target is None:
            raise UserError("unit_invalid")
        profile = await self.bot.db.get(interaction.user.id)
        value = parse_price_number(amount, profile.decimal_separator if profile else ".")
        await ResultView(
            interaction.user.id, [self.line(value, source, target)], text=await self.bot.text_for(interaction),
        ).send(interaction)

    @app_commands.command(name="read-measure", description=EN("read_measure_desc"))
    async def read(self, interaction: discord.Interaction):
        await read_recent(self.bot, interaction, "unit")
