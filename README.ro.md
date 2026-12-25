[English](README.md) · [Español](README.es.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Català](README.ca.md) · [Română](README.ro.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [Русский](README.ru.md)

> [!WARNING]
> Acest proiect a fost dezvoltat în mare parte prin *vibe coding*, cu ajutorul IA. Instalează-l cu prudență și testează-l mai întâi pe un server privat de Discord.

# Bot Discord pentru valute, ore și unități de măsură

Bot găzduit pe propriul server pentru conversii valutare, orare și de unități de măsură. Acceptă 153 de monede și răspunde în 18 limbi.

## Instalare

1. Instalează Git, Docker Engine și extensia Docker Compose.
2. Pregătește tokenul botului și activează **Message Content Intent**.
3. Instalează botul cu domeniile `bot` și `applications.commands`. Acordă permisiunile **View Channels**, **Read Message History** și **Send Messages**. Pentru a publica în fire de discuție, adaugă **Send Messages in Threads**.
4. Clonează depozitul și pregătește fișierul de configurare.

   ```bash
   git clone https://github.com/Dev-LeoB/Discord-Currency-Bot.git discord-time-currency-bot
   cd discord-time-currency-bot
   cp .env.example .env
   ```

5. Setează `DISCORD_TOKEN` în `.env` și păstrează fișierul privat. Pentru teste pe un singur server, completează `DISCORD_GUILD_ID`. Lasă câmpul gol pentru înregistrarea globală a comenzilor.
6. Construiește imaginea și pornește botul.

   ```bash
   docker compose up --build -d
   docker compose logs -f bot
   ```

Docker păstrează profilurile, preferințele de limbă și memoria cache a cursurilor în volumul `bot-data`. Botul rulează fără privilegii de root și nu necesită crearea manuală a directoarelor. Containerul montează `config/` doar pentru citire.

## Utilizare

| Comandă | Funcție |
| --- | --- |
| `/preferences` | Alege limba răspunsurilor. |
| `/profile` | Salvează locația și separatorul zecimal. |
| `/currency`, `/time`, `/measure` | Convertește o valoare introdusă manual. |
| `/read-currency`, `/read-time`, `/read-measure` | Caută valori în ultimele cinci mesaje ale canalului. |

La `/time`, indică țara și orașul, un fus orar precum `UTC` sau `-4`, ori include fusul în oră, de exemplu `14:00 UTC`. Dacă omiți fusul de origine, botul folosește profilul.

În meniul **Apps** al mesajului, alege **Convert Currency**, **Convert Time** sau **Convert Measurement**. Rezultatul rămâne privat până când apeși **Publică**. Poți inversa unitățile deduse de bot.

În **Schimbă monedele**, folosește săgețile de sub fiecare listă pentru a naviga separat prin monedele de origine și de destinație. Verifică perechea și apasă **Aplică**.

Comenzile sunt în engleză. Caută țările după codul de două litere și monedele după codul ISO sau nume. Denumirile provin din [Unicode CLDR](https://cldr.unicode.org/), completate cu expresii din `config/currencies.json`. Cursurile disponibile depind de furnizor. [Licența datelor](config/LICENSE.unicode)

Botul citește textul previzualizărilor Discord fără să deschidă linkuri sau să descarce fișiere. Dacă o postare de pe X arată doar o imagine sau un link fără previzualizare, copiază prețul în mesaj.

## Actualizare sau oprire

```bash
git pull --ff-only
docker compose up --build -d
```

Folosește `docker compose stop` pentru a opri botul păstrând datele. `docker compose down -v` șterge volumul și datele stocate.
