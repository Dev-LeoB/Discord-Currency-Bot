[English](README.md) · [Español](README.es.md) · [Português](README.pt.md) · [Français](README.fr.md) · [Italiano](README.it.md) · [Català](README.ca.md) · [Română](README.ro.md) · [Deutsch](README.de.md) · [日本語](README.ja.md) · [Русский](README.ru.md)

> [!WARNING]
> このプロジェクトの大部分は、AI を活用した「バイブコーディング」で開発されました。導入は慎重に行い、まず非公開の Discord サーバーで動作を確認してください。

# 通貨・時刻・単位を換算する Discord ボット

自分のサーバーで運用できる Discord ボットです。153 通貨に対応し、18 言語で返信できます。

## 導入手順

1. Git、Docker Engine、Docker Compose プラグインをインストールします。
2. ボットのトークンを用意し、**Message Content Intent** を有効にします。
3. スコープに `bot` と `applications.commands` を指定し、**View Channels**、**Read Message History**、**Send Messages** を許可してボットを追加します。スレッドに投稿する場合は **Send Messages in Threads** も許可します。
4. リポジトリをクローンし、設定ファイルを用意します。

   ```bash
   git clone https://github.com/Dev-LeoB/Discord-Currency-Bot.git discord-time-currency-bot
   cd discord-time-currency-bot
   cp .env.example .env
   ```

5. `.env` に `DISCORD_TOKEN` を設定し、ファイルは非公開で管理してください。テスト用にコマンドを特定のサーバーだけに登録する場合は `DISCORD_GUILD_ID` を設定します。グローバル登録には空欄を使います。
6. イメージをビルドしてボットを起動します。

   ```bash
   docker compose up --build -d
   docker compose logs -f bot
   ```

プロフィール、言語設定、為替レートのキャッシュは Docker の `bot-data` ボリュームに保存されます。ボットは一般ユーザー権限で動作し、ホスト側でのディレクトリ作成は不要です。`config/` は読み取り専用でマウントされます。

## 使い方

| コマンド | 機能 |
| --- | --- |
| `/preferences` | 返信言語を選択します。 |
| `/profile` | 所在地と小数点記号を保存します。 |
| `/currency`, `/time`, `/measure` | 入力した値を換算します。 |
| `/read-currency`, `/read-time`, `/read-measure` | チャンネルの直近 5 件のメッセージから値を探します。 |

`/time` では国と都市、または `UTC` や `-4` などのタイムゾーンを指定できます。`14:00 UTC` のように時刻と一緒に入力することもできます。指定を省略するとプロフィールのタイムゾーンが使われます。

メッセージの **Apps** メニューから **Convert Currency**、**Convert Time**、**Convert Measurement** のいずれかを選びます。**公開** を押すまで結果は本人にだけ表示されます。推定された単位は入れ替えられます。

**通貨を変更** では、各リストの下の矢印で変換元と変換先のページを別々に切り替えられます。通貨の組み合わせを確認して **適用** を押します。

コマンド名は英語です。国は 2 文字の国コード、通貨は ISO コードまたは名前で検索できます。通貨名には [Unicode CLDR](https://cldr.unicode.org/) のデータと `config/currencies.json` の俗称を使用します。取得可能な為替レートは提供元によって異なります。 [データのライセンス](config/LICENSE.unicode)

ボットは Discord のリンクプレビューのテキストを読み取ります。リンクを開いたりファイルをダウンロードしたりしません。X の投稿で画像やプレビューのないリンクだけが表示される場合は、金額をメッセージに貼り付けてください。

## 更新と停止

```bash
git pull --ff-only
docker compose up --build -d
```

データを残して停止するには `docker compose stop` を使います。`docker compose down -v` はボリュームと保存データを削除します。
