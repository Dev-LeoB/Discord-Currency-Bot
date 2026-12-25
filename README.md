[English](README.md) · [Español](README.es.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Català](README.ca.md) · [Română](README.ro.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [Русский](README.ru.md)

> [!WARNING]
> This project was heavily vibe-coded with AI assistance. Deploy with caution and test it in a private Discord server before relying on it.

# Discord Time & Currency Bot

A self-hosted Discord bot that converts currencies, times, and measurements. It supports 153 currencies and replies in 18 languages.

## Deployment

1. Install Git, Docker Engine, and the Docker Compose plugin.
2. Have a Discord bot token ready and enable **Message Content Intent**.
3. Install the bot with the `bot` and `applications.commands` scopes. Grant **View Channels**, **Read Message History**, and **Send Messages**. To publish in threads, grant **Send Messages in Threads**.
4. Clone the repository and prepare the environment file. [GitHub cloning guide](https://docs.github.com/en/repositories/creating-and-managing-repositories/cloning-a-repository)

   ```bash
   git clone https://github.com/Dev-LeoB/Discord-Currency-Bot.git discord-time-currency-bot
   cd discord-time-currency-bot
   cp .env.example .env
   ```

5. Set `DISCORD_TOKEN` in `.env`. Keep this file private. Optionally set `DISCORD_GUILD_ID` to register commands in one server during testing. Leave it empty for global registration.
6. Build and start the bot.

   ```bash
   docker compose up --build -d
   docker compose logs -f bot
   ```

Docker stores profiles, language preferences, and the exchange-rate cache in the `bot-data` volume. The bot runs as a non-root user without manual directory setup on the host. The `config/` directory is mounted read-only in the container.

## Use the bot

| Command | What it does |
| --- | --- |
| `/preferences` | Choose your reply language. |
| `/profile` | Save your location and decimal separator. |
| `/currency`, `/time`, `/measure` | Convert a value you enter. |
| `/read-currency`, `/read-time`, `/read-measure` | Look for values in the last five channel messages. |

For `/time`, you can provide a country and city, a zone such as `UTC` or `-4`, or include the zone in the time itself, such as `14:00 UTC`. When you omit the source zone, the bot uses your profile.

To convert a specific message, open its **Apps** menu and choose **Convert Currency**, **Convert Time**, or **Convert Measurement**. Results are private until you select **Publish**. Inferred measurements show the assumed unit and let you swap it.

In **Change currencies**, use the arrows below each list to browse the source and destination independently. Check the currency pair and select **Apply**.

Commands use English names. Search countries by two-letter code and currencies by ISO code or name. Currency names come from [Unicode CLDR](https://cldr.unicode.org/), supplemented by slang in `config/currencies.json`. Rate availability depends on the provider. [Data license](config/LICENSE.unicode)

The bot also reads visible text in Discord link previews. If an X post only shows an image or a link without a preview, paste the price into the message. The bot never opens links or downloads files.

## Update or stop

```bash
git pull --ff-only
docker compose up --build -d
```

Use `docker compose stop` to stop the bot while keeping its data. `docker compose down -v` deletes the Compose volume and its stored data.
