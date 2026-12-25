import discord
from discord import app_commands

from ..i18n import EN, UserError
from ..parsers.message_text import message_fragments
from ..parsers.time_parser import extract
from ..services.time_service import format_time, resolve
from ..ui.views import ResultView


async def read_recent(bot, interaction, domain):
    await interaction.response.defer(ephemeral=True)
    text = await bot.text_for(interaction)
    channel = interaction.channel
    if channel is None or not hasattr(channel, "history"):
        raise UserError("history_unsupported")
    try:
        async for message in channel.history(limit=5):
            if not message.author.bot and await process_message(bot, interaction, message, domain, text):
                return
    except discord.Forbidden as exc:
        raise UserError("history_denied") from exc
    await interaction.followup.send(text("no_recent"), ephemeral=True)


async def process_message(bot, interaction, message, domain, text):
    profile = await bot.db.get(message.author.id)
    decimal = profile.decimal_separator if profile else "."
    fragments = message_fragments(message)
    if domain == "currency":
        currency = profile.currency_code if profile else None
        found = [amount for part in fragments for amount in bot.currency_parser.extract(part, currency, decimal)]
        if not found:
            return False
        target_profile = profile if message.author.id == interaction.user.id else await bot.db.get(interaction.user.id)
        target = target_profile.currency_code if target_profile else bot.currency_config["default_target"]
        if target not in bot.currency_config["aliases"]:
            target = bot.currency_config["default_target"]
        await bot.currency_cog.respond(interaction, found, target, text)
    elif domain == "unit":
        found = [item for part in fragments for item in bot.unit_parser.measurements(part, decimal)]
        if not found:
            return False
        await bot.unit_cog.respond(interaction, found, text)
    else:
        found = [item for part in fragments for item in extract(part)]
        if not found:
            return False
        lines = []
        converted = False
        for expression in found:
            try:
                origin = resolve(expression, profile.timezone if profile else None, message.created_at)
            except UserError as error:
                lines.append(f"{discord.utils.escape_markdown(expression.text)} · {error.localize(text)}")
            else:
                lines.append(format_time(expression, origin, text=text))
                converted = True
        await ResultView(interaction.user.id, lines, publishable=converted, text=text).send(interaction)
    return True


def register_context_menus(bot):
    def menu(domain):
        async def callback(interaction: discord.Interaction, message: discord.Message):
            await interaction.response.defer(ephemeral=True)
            text = await bot.text_for(interaction)
            if not await process_message(bot, interaction, message, domain, text):
                await interaction.followup.send(text("no_message"), ephemeral=True)
        return callback

    for domain in ("currency", "time", "unit"):
        bot.tree.add_command(app_commands.ContextMenu(name=EN(f"menu_{domain}"), callback=menu(domain)))
