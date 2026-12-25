import asyncio

import discord

from ..i18n import EN


MENTIONS = discord.AllowedMentions.none()


def pages(lines, limit=1700):
    current = ""
    for line in lines:
        while len(line) > limit:
            if current:
                yield current
                current = ""
            yield line[:limit]
            line = line[limit:]
        if current and len(current) + len(line) + 1 > limit:
            yield current
            current = ""
        current = f"{current}\n{line}" if current else line
    if current:
        yield current


class ResultView(discord.ui.View):
    def __init__(self, owner, lines, renderer=None, currencies=(), publishable=True, target=None, *, text=EN, measurement_renderer=None):
        super().__init__(timeout=600)
        self.owner = owner
        self.text = text
        self.measurement_renderer = measurement_renderer
        self.swapped = False
        self.publish_button.label = text("publish")
        self.usd_button.label = text("read_usd")
        self.to_usd.label = text("to_usd")
        self.change_button.label = text("change_currencies")
        self.swap_units.label = text("switch_units")
        if measurement_renderer is None:
            self.remove_item(self.swap_units)
        self.lines = lines
        self.renderer = renderer
        self.currencies = currencies
        self.source = None
        self.target = target
        self.to_usd.disabled = target == "USD"
        self.publish_button.disabled = not publishable
        self.lock = asyncio.Lock()
        self.published = False
        self.sent_pages = 0
        if renderer is None:
            self.remove_item(self.usd_button)
            self.remove_item(self.to_usd)
            self.remove_item(self.change_button)

    def preview(self):
        chunks = list(pages(self.lines))
        if len(chunks) == 1:
            return chunks[0]
        return chunks[0] + "\n" + self.text("continued")

    async def send(self, interaction):
        await interaction.followup.send(self.preview(), view=self, ephemeral=True, allowed_mentions=MENTIONS)
        await self.send_extra(interaction)

    async def send_extra(self, interaction):
        for chunk in list(pages(self.lines))[1:]:
            await interaction.followup.send(chunk, ephemeral=True, allowed_mentions=MENTIONS)

    async def interaction_check(self, interaction):
        return interaction.user.id == self.owner

    @discord.ui.button(label=EN("publish"), emoji="📢", style=discord.ButtonStyle.primary)
    async def publish_button(self, interaction, button):
        await interaction.response.defer()
        async with self.lock:
            if self.published or button.disabled:
                return
            if interaction.channel is None:
                await interaction.followup.send(self.text("publish_channel"), ephemeral=True)
                return
            chunks = list(pages(self.lines))
            try:
                while self.sent_pages < len(chunks):
                    chunk = chunks[self.sent_pages]
                    await interaction.channel.send(
                        self.text("publish_by", user=interaction.user.mention) + f"\n{chunk}",
                        allowed_mentions=MENTIONS,
                    )
                    self.sent_pages += 1
            except discord.HTTPException:
                if self.sent_pages:
                    for item in self.children:
                        if item is not button:
                            item.disabled = True
                    await interaction.edit_original_response(view=self)
                await interaction.followup.send(self.text("publish_retry"), ephemeral=True)
                return
            self.published = True
            for item in self.children:
                item.disabled = True
            await interaction.edit_original_response(view=self)
            self.stop()

    @discord.ui.button(label=EN("read_usd"), emoji="💵")
    async def usd_button(self, interaction, button):
        await interaction.response.defer()
        await self.recalculate(interaction, {"source": "USD"})

    @discord.ui.button(label=EN("to_usd"), emoji="💱")
    async def to_usd(self, interaction, button):
        await interaction.response.defer()
        await self.recalculate(interaction, {"target": "USD"})

    @discord.ui.button(label=EN("change_currencies"), emoji="🔄")
    async def change_button(self, interaction, button):
        if self.published or self.sent_pages:
            await interaction.response.send_message(self.text("publish_started"), ephemeral=True)
            return
        await interaction.response.defer()
        picker = CurrencyOptions(self, interaction)
        await interaction.followup.send(picker.summary(), view=picker, ephemeral=True)

    @discord.ui.button(label=EN("switch_units"), emoji="📏")
    async def swap_units(self, interaction, button):
        await interaction.response.defer()
        async with self.lock:
            if self.published or self.sent_pages or self.is_finished():
                await interaction.followup.send(self.text("conversion_closed"), ephemeral=True)
                return
            self.swapped = not self.swapped
            self.lines = self.measurement_renderer(self.swapped)
            await self.update_result(interaction)

    async def update_result(self, interaction, original=None):
        await (original or interaction).edit_original_response(
            content=self.preview(), view=self, allowed_mentions=MENTIONS,
        )
        await self.send_extra(interaction)

    async def recalculate(self, interaction, changes, original=None):
        async with self.lock:
            if self.published or self.sent_pages or self.is_finished():
                await interaction.followup.send(self.text("conversion_closed"), ephemeral=True)
                return False
            self.source = changes.get("source", self.source)
            self.target = changes.get("target", self.target)
            self.lines, publishable = self.renderer(self.source, self.target)
            self.publish_button.disabled = not publishable
            self.to_usd.disabled = self.target == "USD"
            await self.update_result(interaction, original)
            return True


class CurrencyOptions(discord.ui.View):
    # One source slot is reserved for automatic detection.
    PAGE_SIZE = 24

    def __init__(self, result, original):
        super().__init__(timeout=600)
        self.result = result
        self.original = original
        self.text = result.text
        self.apply.label = self.text("apply")
        self.changes = {}
        self.codes = sorted(result.currencies)
        self.last_page = (len(self.codes) - 1) // self.PAGE_SIZE
        self.pages = {}
        self.lock = asyncio.Lock()
        for field in ("source", "target"):
            current = getattr(result, field)
            self.pages[field] = self.codes.index(current) // self.PAGE_SIZE if current in self.codes else 0
            self.render_field(field)

    async def interaction_check(self, interaction):
        return interaction.user.id == self.result.owner

    def summary(self):
        source = self.changes.get("source", self.result.source) or self.text("detect_auto")
        target = self.changes.get("target", self.result.target)
        return self.text("currency_options") + f"\n{source} → {target}"

    def render_field(self, field):
        if field == "source":
            selector, previous, next_button = self.source, self.source_previous, self.source_next
        else:
            selector, previous, next_button = self.target, self.target_previous, self.target_next

        page = self.pages[field]
        start = page * self.PAGE_SIZE
        group = self.codes[start:start + self.PAGE_SIZE]
        current = self.changes.get(field, getattr(self.result, field))
        options = [discord.SelectOption(label=code, default=code == current) for code in group]
        if field == "source":
            options.insert(0, discord.SelectOption(
                label=self.text("detect_auto"), value="auto", default=current is None,
            ))
        selector.options = options
        label = self.text(field + "_picker")
        selector.placeholder = f"{label} · {group[0]} – {group[-1]}"
        previous.label = f"{label} · {page + 1}/{self.last_page + 1}"
        previous.disabled = page == 0
        next_button.disabled = page == self.last_page

    async def update_field(self, interaction, field, step=0):
        async with self.lock:
            if self.is_finished():
                await interaction.response.send_message(self.text("conversion_closed"), ephemeral=True)
                return
            if step:
                self.pages[field] = min(self.last_page, max(0, self.pages[field] + step))
            else:
                value = interaction.data["values"][0]
                self.changes[field] = None if value == "auto" else value
            self.render_field(field)
            await interaction.response.edit_message(content=self.summary(), view=self)

    @discord.ui.select(row=0)
    async def source(self, interaction, selector):
        await self.update_field(interaction, "source")

    @discord.ui.button(emoji="◀️", row=1)
    async def source_previous(self, interaction, button):
        await self.update_field(interaction, "source", -1)

    @discord.ui.button(emoji="▶️", row=1)
    async def source_next(self, interaction, button):
        await self.update_field(interaction, "source", 1)

    @discord.ui.select(row=2)
    async def target(self, interaction, selector):
        await self.update_field(interaction, "target")

    @discord.ui.button(emoji="◀️", row=3)
    async def target_previous(self, interaction, button):
        await self.update_field(interaction, "target", -1)

    @discord.ui.button(emoji="▶️", row=3)
    async def target_next(self, interaction, button):
        await self.update_field(interaction, "target", 1)

    @discord.ui.button(label=EN("apply"), style=discord.ButtonStyle.primary, row=4)
    async def apply(self, interaction, button):
        await interaction.response.defer()
        async with self.lock:
            if self.is_finished():
                return
            applied = await self.result.recalculate(interaction, self.changes.copy(), self.original)
            message = self.text("currencies_updated") if applied else self.text("conversion_closed")
            await interaction.edit_original_response(content=message, view=None)
            self.stop()
