import logging
import os
from pathlib import Path

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands

from .cogs.context_menus import register_context_menus
from .cogs.currency_cog import CurrencyCog
from .cogs.profile_cog import ProfileCog
from .cogs.time_cog import TimeCog
from .cogs.unit_cog import UnitCog
from .config_loader import load_config, read_config
from .database import Database
from .i18n import Text, UserError
from .parsers.currency_parser import CurrencyParser
from .parsers.unit_parser import UnitParser
from .services.currency_service import CurrencyService
from .ui.views import MENTIONS


LOG = logging.getLogger(__name__)


class UtilityBot(commands.Bot):
    def __init__(self, guild_id):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(command_prefix=commands.when_mentioned, intents=intents, allowed_mentions=MENTIONS)
        self.guild_id = guild_id
        self.session = None
        self.currency_config, self.locations, self.units = load_config()
        self.db = Database(Path("data/bot.db"))
        unit_aliases = [alias for code, unit in self.units.items() for alias in [code, *unit["aliases"]]]
        self.currency_parser = CurrencyParser({**self.currency_config, "physical_units": unit_aliases})
        self.unit_parser = UnitParser(
            self.units, self.currency_parser.money_prefixes, read_config("measurement_context"),
        )
        self.tree.on_error = self.command_error

    async def on_message(self, message):
        pass

    async def setup_hook(self):
        await self.db.initialize()
        self.session = aiohttp.ClientSession()
        self.currency_service = CurrencyService(
            self.session, Path("data/rates_cache.json"), self.currency_config["aliases"],
        )
        self.currency_cog = CurrencyCog(self)
        self.unit_cog = UnitCog(self)
        for cog in (ProfileCog(self), self.currency_cog, self.unit_cog, TimeCog(self)):
            await self.add_cog(cog)
        register_context_menus(self)
        if self.guild_id:
            guild = discord.Object(id=self.guild_id)
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
        else:
            synced = await self.tree.sync()
        LOG.info("Commands synced: %d", len(synced))

    async def text_for(self, interaction):
        return Text(await self.db.language(interaction.user.id))

    async def command_error(self, interaction, error):
        cause = getattr(error, "original", error)
        try:
            text = await self.text_for(interaction)
        except Exception:
            LOG.exception("Could not load the reply language.")
            text = Text()
        if isinstance(cause, UserError):
            message = cause.localize(text)
        elif isinstance(cause, app_commands.CheckFailure):
            message = text("command_unavailable")
        else:
            LOG.error("Interaction failed.", exc_info=cause)
            message = text("command_failed")
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)

    async def close(self):
        try:
            await super().close()
        finally:
            if self.session is not None:
                await self.session.close()


def main():
    token = os.environ.get("DISCORD_TOKEN")
    if not token:
        raise SystemExit("Set DISCORD_TOKEN before starting the bot.")
    guild_id = os.environ.get("DISCORD_GUILD_ID", "").strip()
    UtilityBot(int(guild_id) if guild_id else None).run(token)


if __name__ == "__main__":
    main()
