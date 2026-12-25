[English](README.md) · [Español](README.es.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Català](README.ca.md) · [Română](README.ro.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [Русский](README.ru.md)

> [!WARNING]
> Este projeto foi desenvolvido em grande parte com IA por meio de *vibe coding*. Implante com cautela e teste primeiro em um servidor privado do Discord.

# Bot do Discord para moedas, horários e medidas

Bot auto-hospedado para converter moedas, horários e medidas. Suporta 153 moedas e responde em 18 idiomas.

## Implantação

1. Instale o Git, o Docker Engine e o plugin Docker Compose.
2. Tenha o token do bot em mãos e ative **Message Content Intent**.
3. Instale o bot com os escopos `bot` e `applications.commands`. Conceda **View Channels**, **Read Message History** e **Send Messages**. Para publicar em tópicos, inclua **Send Messages in Threads**.
4. Clone o repositório e prepare o arquivo de configuração.

   ```bash
   git clone https://github.com/Dev-LeoB/Discord-Currency-Bot.git discord-time-currency-bot
   cd discord-time-currency-bot
   cp .env.example .env
   ```

5. Defina `DISCORD_TOKEN` no arquivo `.env` e mantenha-o privado. Para testar em um único servidor, preencha `DISCORD_GUILD_ID`. Deixe o campo vazio para registrar os comandos globalmente.
6. Compile a imagem e inicie o bot.

   ```bash
   docker compose up --build -d
   docker compose logs -f bot
   ```

O Docker armazena os perfis, as preferências de idioma e o cache de cotações no volume `bot-data`. O bot roda sem privilégios de root e dispensa a criação manual de pastas. O contêiner monta `config/` como somente leitura.

## Como usar

| Comando | Função |
| --- | --- |
| `/preferences` | Escolha o idioma das respostas. |
| `/profile` | Salve sua localização e o separador decimal. |
| `/currency`, `/time`, `/measure` | Converta um valor digitado. |
| `/read-currency`, `/read-time`, `/read-measure` | Procure valores nas últimas cinco mensagens do canal. |

Em `/time`, indique país e cidade, um fuso como `UTC` ou `-4`, ou inclua o fuso na hora, como `14:00 UTC`. Se você omitir a origem, o bot usa seu perfil.

No menu **Apps** da mensagem, escolha **Convert Currency**, **Convert Time** ou **Convert Measurement**. O resultado fica privado até você clicar em **Publicar**. Você pode inverter a unidade presumida pelo bot.

Em **Alterar moedas**, use as setas abaixo de cada lista para navegar pela origem e pelo destino separadamente. Confira o par e clique em **Aplicar**.

Os comandos estão em inglês. Pesquise países pelo código de duas letras e moedas pelo código ISO ou nome. Os nomes vêm do [Unicode CLDR](https://cldr.unicode.org/) e as gírias de `config/currencies.json`. As cotações dependem do provedor. [Licença dos dados](config/LICENSE.unicode)

O bot lê o texto das prévias do Discord sem abrir links ou baixar arquivos. Se uma publicação do X só mostrar uma imagem ou um link sem prévia, cole o preço na mensagem.

## Atualizar ou parar

```bash
git pull --ff-only
docker compose up --build -d
```

Use `docker compose stop` para parar o bot e manter os dados. `docker compose down -v` apaga o volume e os dados armazenados.
