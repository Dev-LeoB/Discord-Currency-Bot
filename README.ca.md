[English](README.md) · [Español](README.es.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Català](README.ca.md) · [Română](README.ro.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [Русский](README.ru.md)

> [!WARNING]
> Aquest projecte s’ha desenvolupat en gran part amb *vibe coding* i l’ajuda de la IA. Desplega’l amb prudència i prova’l primer en un servidor privat de Discord.

# Bot de Discord per a divises, hores i mesures

Bot que pots allotjar al teu servidor per convertir divises, hores i mesures. Admet 153 divises i respon en 18 idiomes.

## Desplegament

1. Instal·la Git, Docker Engine i el connector Docker Compose.
2. Tingues a mà el testimoni del bot i activa **Message Content Intent**.
3. Instal·la el bot amb els àmbits `bot` i `applications.commands`. Atorga els permisos **View Channels**, **Read Message History** i **Send Messages**. Per publicar en fils, afegeix **Send Messages in Threads**.
4. Clona el repositori i prepara el fitxer de configuració.

   ```bash
   git clone https://github.com/Dev-LeoB/Discord-Currency-Bot.git discord-time-currency-bot
   cd discord-time-currency-bot
   cp .env.example .env
   ```

5. Defineix `DISCORD_TOKEN` a `.env` i mantén el fitxer en privat. Per fer proves en un sol servidor, indica `DISCORD_GUILD_ID`. Deixa’l buit per registrar les ordres globalment.
6. Crea la imatge i engega el bot.

   ```bash
   docker compose up --build -d
   docker compose logs -f bot
   ```

Docker desa els perfils, les preferències d’idioma i la memòria cau dels tipus de canvi al volum `bot-data`. El bot s’executa sense privilegis de root i no cal crear carpetes manualment. El contenidor munta `config/` en mode de només lectura.

## Ús del bot

| Ordre | Funció |
| --- | --- |
| `/preferences` | Tria l’idioma de les respostes. |
| `/profile` | Desa la ubicació i el separador decimal. |
| `/currency`, `/time`, `/measure` | Converteix un valor introduït manualment. |
| `/read-currency`, `/read-time`, `/read-measure` | Cerca valors als últims cinc missatges del canal. |

Amb `/time` pots indicar un país i una ciutat, un fus com `UTC` o `-4`, o afegir-lo a l’hora, com ara `14:00 UTC`. Si omets l’origen, el bot fa servir el perfil.

Al menú **Apps** del missatge, tria **Convert Currency**, **Convert Time** o **Convert Measurement**. El resultat és privat fins que prems **Publica**. Pots invertir les unitats que el bot ha deduït.

A **Canvia les divises**, utilitza les fletxes de sota de cada llista per navegar per l’origen i la destinació per separat. Revisa el parell i prem **Aplica**.

Les ordres són en anglès. Cerca els països pel codi de dues lletres i les divises pel codi ISO o pel nom. Els noms provenen d’[Unicode CLDR](https://cldr.unicode.org/) i es complementen amb expressions de `config/currencies.json`. Els tipus de canvi depenen del proveïdor. [Llicència de les dades](config/LICENSE.unicode)

El bot llegeix el text de les previsualitzacions de Discord sense obrir enllaços ni descarregar fitxers. Si una publicació d’X només mostra una imatge o un enllaç sense previsualització, enganxa el preu al missatge.

## Actualització o aturada

```bash
git pull --ff-only
docker compose up --build -d
```

Utilitza `docker compose stop` per aturar el bot i conservar les dades. `docker compose down -v` esborra el volum i el contingut.
