[English](README.md) · [Español](README.es.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Català](README.ca.md) · [Română](README.ro.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [Русский](README.ru.md)

> [!WARNING]
> Este proyecto se desarrolló en gran medida mediante *vibe coding* con IA. Despliégalo con cautela y pruébalo en un servidor privado de Discord antes de depender de él.

# Bot de Discord para divisas, horas y medidas

Bot autohospedado de Discord para convertir divisas, horas y medidas. Admite 153 divisas y ofrece respuestas en 18 idiomas.

## Despliegue

1. Instala Git, Docker Engine y el complemento Docker Compose.
2. Ten a mano el token del bot y habilita **Message Content Intent**.
3. Instala el bot con los ámbitos `bot` y `applications.commands`. Otorga **View Channels**, **Read Message History** y **Send Messages**. Para publicar en hilos, otorga **Send Messages in Threads**.
4. Clona el repositorio y prepara el archivo de configuración. [Guía de GitHub para clonar repositorios](https://docs.github.com/es/repositories/creating-and-managing-repositories/cloning-a-repository)

   ```bash
   git clone https://github.com/Dev-LeoB/Discord-Currency-Bot.git discord-time-currency-bot
   cd discord-time-currency-bot
   cp .env.example .env
   ```

5. Configura `DISCORD_TOKEN` en `.env` y mantén ese archivo en privado. Puedes indicar `DISCORD_GUILD_ID` para registrar los comandos en un único servidor durante las pruebas. Déjalo vacío para registrarlos globalmente.
6. Construye e inicia el bot.

   ```bash
   docker compose up --build -d
   docker compose logs -f bot
   ```

Docker guarda los perfiles, las preferencias de idioma y la caché de tasas en el volumen `bot-data`. El bot se ejecuta sin privilegios y no requiere preparar carpetas ni cambiar permisos en el servidor. El contenedor monta `config/` en modo de solo lectura.

## Usar el bot

| Comando | Qué hace |
| --- | --- |
| `/preferences` | Elige el idioma de las respuestas. |
| `/profile` | Guarda tu ubicación y separador decimal. |
| `/currency`, `/time`, `/measure` | Convierte un valor introducido manualmente. |
| `/read-currency`, `/read-time`, `/read-measure` | Busca valores en los últimos cinco mensajes del canal. |

En `/time` puedes indicar un país y una ciudad, una zona como `UTC` o `-4`, o incluirla en la hora, como `14:00 UTC`. Si omites la zona de origen, el bot usa tu perfil.

Para convertir un mensaje específico, abre su menú **Apps** y elige **Convert Currency**, **Convert Time** o **Convert Measurement**. Los resultados son privados hasta que eliges **Publicar**. Si el bot deduce la unidad de una medida, muestra cuál asumió y permite invertirla.

En **Cambiar divisas**, usa las flechas debajo de cada lista para recorrer el origen y el destino por separado. Revisa el par de divisas y pulsa **Aplicar**.

Los comandos se escriben en inglés. Puedes buscar un país por su código de dos letras y una divisa por su código ISO o nombre. Los nombres de divisas provienen de [Unicode CLDR](https://cldr.unicode.org/) y se complementan con modismos en `config/currencies.json`. Las tasas disponibles dependen del proveedor. [Licencia de los datos](config/LICENSE.unicode)

El bot también lee el texto visible en las vistas previas que entrega Discord. Si una publicación de X solo muestra una imagen o un enlace sin vista previa, copia el precio al mensaje. El bot no abre enlaces ni descarga archivos.

## Actualizar o detener

```bash
git pull --ff-only
docker compose up --build -d
```

Usa `docker compose stop` para detener el bot y conservar los datos. `docker compose down -v` elimina el volumen de Compose y sus datos.
