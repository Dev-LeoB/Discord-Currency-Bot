import discord
from discord import app_commands

from ..i18n import EN
from ..parsers.time_parser import parse_input
from ..services.time_service import format_time, resolve
from ..ui.views import ResultView
from .context_menus import read_recent
from .profile_cog import LocationCommands


class TimeCog(LocationCommands):
    @app_commands.command(name="time", description=EN("time_desc"))
    @app_commands.autocomplete(
        country=LocationCommands.countries, city=LocationCommands.cities,
        destination_country=LocationCommands.countries, destination_city=LocationCommands.destination_cities,
    )
    async def time(
        self, interaction: discord.Interaction, time: str, country: str, city: str,
        destination_country: str | None = None, destination_city: str | None = None,
    ):
        await interaction.response.defer(ephemeral=True)
        origin_zone = self.location(country, city)["timezone"]
        target = None
        if destination_country or destination_city:
            target = self.location(destination_country, destination_city)["timezone"]
        expression = parse_input(time)
        origin = resolve(expression, origin_zone, interaction.created_at)
        text = await self.bot.text_for(interaction)
        await ResultView(
            interaction.user.id, [format_time(expression, origin, target, text)], text=text,
        ).send(interaction)

    @app_commands.command(name="read-time", description=EN("read_time_desc"))
    async def read(self, interaction: discord.Interaction):
        await read_recent(self.bot, interaction, "time")
