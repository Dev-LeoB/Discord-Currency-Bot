[English](README.md) · [Español](README.es.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Català](README.ca.md) · [Română](README.ro.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [Русский](README.ru.md)

> [!WARNING]
> Ce projet a été largement développé en *vibe coding* avec l’aide de l’IA. Déployez-le avec prudence et testez-le d’abord sur un serveur Discord privé.

# Bot Discord de conversion de devises, d’heures et de mesures

Ce bot auto-hébergé convertit des devises, des heures et des mesures. Il prend en charge 153 devises et répond en 18 langues.

## Déploiement

1. Installez Git, Docker Engine et le module Docker Compose.
2. Munissez-vous du jeton du bot et activez **Message Content Intent**.
3. Installez le bot avec les portées `bot` et `applications.commands`. Accordez les permissions **View Channels**, **Read Message History** et **Send Messages**. Pour publier dans des fils, ajoutez **Send Messages in Threads**.
4. Clonez le dépôt et préparez le fichier de configuration.

   ```bash
   git clone https://github.com/Dev-LeoB/Discord-Currency-Bot.git discord-time-currency-bot
   cd discord-time-currency-bot
   cp .env.example .env
   ```

5. Renseignez `DISCORD_TOKEN` dans `.env` et gardez ce fichier privé. Renseignez `DISCORD_GUILD_ID` pour tester sur un seul serveur. Laissez ce champ vide pour enregistrer les commandes globalement.
6. Construisez l’image et démarrez le bot.

   ```bash
   docker compose up --build -d
   docker compose logs -f bot
   ```

Docker conserve les profils, les préférences de langue et le cache des taux dans le volume `bot-data`. Le bot fonctionne sans privilèges root et sans création manuelle de dossiers. Le conteneur monte `config/` en lecture seule.

## Utilisation

| Commande | Fonction |
| --- | --- |
| `/preferences` | Choisir la langue des réponses. |
| `/profile` | Enregistrer votre lieu et votre séparateur décimal. |
| `/currency`, `/time`, `/measure` | Convertir une valeur saisie. |
| `/read-currency`, `/read-time`, `/read-measure` | Rechercher des valeurs dans les cinq derniers messages du salon. |

Avec `/time`, indiquez un pays et une ville, un fuseau comme `UTC` ou `-4`, ou ajoutez le fuseau à l’heure, par exemple `14:00 UTC`. À défaut, le bot utilise votre profil.

Dans le menu **Apps** du message, choisissez **Convert Currency**, **Convert Time** ou **Convert Measurement**. Le résultat reste privé jusqu’au clic sur **Publier**. Vous pouvez inverser les unités déduites par le bot.

Dans **Modifier les devises**, les flèches sous chaque liste permettent de parcourir séparément les devises de départ et d’arrivée. Vérifiez la paire puis cliquez sur **Appliquer**.

Les commandes sont en anglais. Cherchez un pays par son code à deux lettres et une devise par son code ISO ou son nom. Les noms proviennent d’[Unicode CLDR](https://cldr.unicode.org/), complétés par les expressions de `config/currencies.json`. Les taux dépendent du fournisseur. [Licence des données](config/LICENSE.unicode)

Le bot lit le texte des aperçus Discord sans ouvrir les liens ni télécharger de fichiers. Si une publication X affiche uniquement une image ou un lien sans aperçu, copiez le prix dans le message.

## Mise à jour ou arrêt

```bash
git pull --ff-only
docker compose up --build -d
```

Utilisez `docker compose stop` pour arrêter le bot en conservant les données. `docker compose down -v` supprime le volume et son contenu.
