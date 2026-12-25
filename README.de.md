[English](README.md) · [Español](README.es.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Català](README.ca.md) · [Română](README.ro.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [Русский](README.ru.md)

> [!WARNING]
> Dieses Projekt entstand größtenteils durch KI-gestütztes *Vibe Coding*. Gehe bei der Bereitstellung vorsichtig vor und teste den Bot zuerst auf einem privaten Discord-Server.

# Discord-Bot für Währungen, Uhrzeiten und Maßeinheiten

Ein selbst gehosteter Discord-Bot zum Umrechnen von Währungen, Uhrzeiten und Maßeinheiten. Er unterstützt 153 Währungen und antwortet in 18 Sprachen.

## Bereitstellung

1. Installiere Git, Docker Engine und das Docker-Compose-Plugin.
2. Halte den Bot-Token bereit und aktiviere **Message Content Intent**.
3. Installiere den Bot mit den Bereichen `bot` und `applications.commands`. Erteile **View Channels**, **Read Message History** und **Send Messages**. Für Beiträge in Threads ist zusätzlich **Send Messages in Threads** erforderlich.
4. Klone das Repository und bereite die Konfigurationsdatei vor.

   ```bash
   git clone https://github.com/Dev-LeoB/Discord-Currency-Bot.git discord-time-currency-bot
   cd discord-time-currency-bot
   cp .env.example .env
   ```

5. Trage `DISCORD_TOKEN` in `.env` ein und halte die Datei geheim. Setze `DISCORD_GUILD_ID` für Tests auf einem einzelnen Server. Für die globale Registrierung bleibt das Feld leer.
6. Erstelle das Image und starte den Bot.

   ```bash
   docker compose up --build -d
   docker compose logs -f bot
   ```

Docker speichert Profile, Spracheinstellungen und den Wechselkurs-Cache im Volume `bot-data`. Der Bot läuft ohne Root-Rechte. Du musst keine Verzeichnisse von Hand anlegen. Der Container bindet `config/` schreibgeschützt ein.

## Bedienung

| Befehl | Funktion |
| --- | --- |
| `/preferences` | Antwortsprache auswählen. |
| `/profile` | Standort und Dezimalzeichen speichern. |
| `/currency`, `/time`, `/measure` | Einen eingegebenen Wert umrechnen. |
| `/read-currency`, `/read-time`, `/read-measure` | Die letzten fünf Nachrichten des Kanals nach Werten durchsuchen. |

Bei `/time` kannst du Land und Stadt oder eine Zeitzone wie `UTC` oder `-4` angeben. Die Zeitzone kann auch direkt in der Uhrzeit stehen, etwa `14:00 UTC`. Ohne Angabe verwendet der Bot dein Profil.

Wähle im Menü **Apps** einer Nachricht **Convert Currency**, **Convert Time** oder **Convert Measurement**. Das Ergebnis bleibt privat, bis du auf **Veröffentlichen** klickst. Automatisch erkannte Maßeinheiten lassen sich tauschen.

Unter **Währungen ändern** kannst du mit den Pfeilen unter jeder Liste unabhängig durch Ausgangs- und Zielwährungen blättern. Prüfe das Währungspaar und klicke auf **Übernehmen**.

Die Befehle haben englische Namen. Suche Länder über den zweistelligen Ländercode und Währungen über ISO-Code oder Namen. Die Namen stammen aus [Unicode CLDR](https://cldr.unicode.org/), ergänzt durch umgangssprachliche Begriffe aus `config/currencies.json`. Verfügbare Kurse hängen vom Anbieter ab. [Datenlizenz](config/LICENSE.unicode)

Der Bot liest den Text der Discord-Linkvorschau, ohne Links aufzurufen oder Dateien herunterzuladen. Zeigt ein Beitrag auf X nur ein Bild oder einen Link ohne Vorschau, kopiere den Preis in die Nachricht.

## Aktualisieren oder anhalten

```bash
git pull --ff-only
docker compose up --build -d
```

Mit `docker compose stop` hältst du den Bot an und behältst die Daten. `docker compose down -v` löscht das Volume samt Inhalt.
