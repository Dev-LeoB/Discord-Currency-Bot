import discord
from discord import app_commands
from discord.ext import commands

from ..database import Profile
from ..config_loader import read_config
from ..i18n import EN, LANGUAGES, Text, UserError
from ..parsers.context import normalize


def choices(values, query):
    query = normalize(query)
    return [
        app_commands.Choice(name=value, value=value)
        for value in values if query in normalize(value)
    ][:25]


REGIONS = read_config("regions")


class LocationCommands(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def countries(self, interaction: discord.Interaction, current: str):
        query = normalize(current)
        countries = sorted(self.bot.locations, key=normalize)
        countries.sort(key=lambda country: REGIONS.get(country) != current.upper())
        return [
            app_commands.Choice(name=country, value=country)
            for country in countries
            if query in normalize(country) or REGIONS.get(country) == current.upper()
        ][:25]

    async def cities(self, interaction: discord.Interaction, current: str):
        return choices(self.bot.locations.get(getattr(interaction.namespace, "country", ""), {}), current)

    async def destination_cities(self, interaction: discord.Interaction, current: str):
        country = getattr(interaction.namespace, "destination_country", "")
        return choices(self.bot.locations.get(country, {}), current)

    def location(self, country, city):
        try:
            return self.bot.locations[country][city]
        except KeyError as exc:
            raise UserError("location_invalid") from exc


class ProfileCog(LocationCommands):
    @app_commands.command(name="profile", description=EN("profile_desc"))
    @app_commands.autocomplete(country=LocationCommands.countries, city=LocationCommands.cities)
    @app_commands.choices(decimal=[
        app_commands.Choice(name=EN("decimal_dot"), value="."),
        app_commands.Choice(name=EN("decimal_comma"), value=","),
    ])
    async def profile(self, interaction: discord.Interaction, country: str, city: str, decimal: str = "."):
        await interaction.response.defer(ephemeral=True)
        location = self.location(country, city)
        await self.bot.db.save(Profile(
            interaction.user.id, country, city, location["currency"], location["timezone"], decimal,
        ))
        text = await self.bot.text_for(interaction)
        await interaction.followup.send(
            text("profile_saved", city=city, country=country, currency=location["currency"], decimal=decimal),
            ephemeral=True,
        )

    @app_commands.command(name="preferences", description=EN("preferences_desc"))
    @app_commands.choices(language=[
        app_commands.Choice(name=name, value=code) for code, name in LANGUAGES.items()
    ])
    async def preferences(self, interaction: discord.Interaction, language: str):
        await interaction.response.defer(ephemeral=True)
        await self.bot.db.save_language(interaction.user.id, language)
        await interaction.followup.send(Text(language)("language_saved"), ephemeral=True)
