[English](README.md) · [Español](README.es.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Català](README.ca.md) · [Română](README.ro.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [Русский](README.ru.md)

> [!WARNING]
> Questo progetto è stato sviluppato in gran parte con il *vibe coding* e l’aiuto dell’IA. Distribuiscilo con cautela e provalo prima su un server Discord privato.

# Bot Discord per valute, orari e misure

Bot da ospitare sul proprio server per convertire valute, orari e misure. Supporta 153 valute e risponde in 18 lingue.

## Installazione

1. Installa Git, Docker Engine e il plugin Docker Compose.
2. Prepara il token del bot e attiva **Message Content Intent**.
3. Installa il bot con gli ambiti `bot` e `applications.commands`. Concedi i permessi **View Channels**, **Read Message History** e **Send Messages**. Per pubblicare nei thread, aggiungi **Send Messages in Threads**.
4. Clona il repository e prepara il file di configurazione.

   ```bash
   git clone https://github.com/Dev-LeoB/Discord-Currency-Bot.git discord-time-currency-bot
   cd discord-time-currency-bot
   cp .env.example .env
   ```

5. Imposta `DISCORD_TOKEN` in `.env` e mantieni privato il file. Per le prove su un singolo server imposta `DISCORD_GUILD_ID`. Lascialo vuoto per registrare i comandi globalmente.
6. Crea l’immagine e avvia il bot.

   ```bash
   docker compose up --build -d
   docker compose logs -f bot
   ```

Docker salva profili, preferenze linguistiche e cache dei tassi nel volume `bot-data`. Il bot viene eseguito senza privilegi di root e non richiede la creazione manuale di cartelle. Il container monta `config/` in sola lettura.

## Uso del bot

| Comando | Funzione |
| --- | --- |
| `/preferences` | Scegli la lingua delle risposte. |
| `/profile` | Salva posizione e separatore decimale. |
| `/currency`, `/time`, `/measure` | Converti un valore inserito manualmente. |
| `/read-currency`, `/read-time`, `/read-measure` | Cerca valori negli ultimi cinque messaggi del canale. |

Con `/time` puoi indicare paese e città, un fuso come `UTC` o `-4`, oppure includerlo nell’orario, ad esempio `14:00 UTC`. Se ometti il fuso di origine, il bot usa il profilo.

Dal menu **Apps** del messaggio scegli **Convert Currency**, **Convert Time** o **Convert Measurement**. Il risultato rimane privato finché non premi **Pubblica**. Puoi invertire le unità dedotte dal bot.

In **Cambia valute**, usa le frecce sotto ciascun elenco per scorrere separatamente le valute di origine e di destinazione. Controlla la coppia e premi **Applica**.

I comandi sono in inglese. Cerca i paesi per codice di due lettere e le valute per codice ISO o nome. I nomi provengono da [Unicode CLDR](https://cldr.unicode.org/) e sono integrati con espressioni colloquiali in `config/currencies.json`. I tassi dipendono dal fornitore. [Licenza dei dati](config/LICENSE.unicode)

Il bot legge il testo delle anteprime Discord senza aprire link o scaricare file. Se un post su X mostra solo un’immagine o un link senza anteprima, incolla il prezzo nel messaggio.

## Aggiornamento o arresto

```bash
git pull --ff-only
docker compose up --build -d
```

Usa `docker compose stop` per fermare il bot conservando i dati. `docker compose down -v` elimina il volume e i dati contenuti.
