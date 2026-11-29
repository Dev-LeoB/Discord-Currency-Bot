import discord
from discord import app_commands

from ..i18n import EN, UserError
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
    @app_commands.describe(zone=EN("time_zone_option"), destination_zone=EN("time_zone_option"))
    async def time(
        self, interaction: discord.Interaction, time: str,
        country: str | None = None, city: str | None = None, zone: str | None = None,
        destination_country: str | None = None, destination_city: str | None = None,
        destination_zone: str | None = None,
    ):
        await interaction.response.defer(ephemeral=True)
        expression = parse_input(time)
        zone = zone.strip() if zone else None
        origin_zone = self.selected_zone(zone, country, city)
        target = self.selected_zone(destination_zone, destination_country, destination_city)
        if expression.zone and zone:
            raise UserError("time_zone_repeated")
        if not (expression.zone or origin_zone):
            profile = await self.bot.db.get(interaction.user.id)
            origin_zone = profile.timezone if profile else None
        origin = resolve(expression, origin_zone, interaction.created_at)
        text = await self.bot.text_for(interaction)
        await ResultView(
            interaction.user.id, [format_time(expression, origin, target, text)], text=text,
        ).send(interaction)

    def selected_zone(self, zone, country, city):
        zone = zone.strip() if zone else None
        if country or city:
            if zone:
                raise UserError("time_zone_or_location")
            return self.location(country, city)["timezone"]
        return zone

    @app_commands.command(name="read-time", description=EN("read_time_desc"))
    async def read(self, interaction: discord.Interaction):
        await read_recent(self.bot, interaction, "time")
