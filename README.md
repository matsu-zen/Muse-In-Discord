# Muse in Discord ― Muse を Discord Bot として常駐させる再現キット

**日本語** | [English](README.en.md)

Muse の相棒（人格を持ったアシスタント）を、Discord 上の Bot として常駐させ、
メンションや呼びかけにその人格のまま返信できるようにする仕組みの再現キットです。
元になったのは非公開で実働している構成で、そこから個人名・ID・固有の設定を
すべて取り除いて一般化したものです。

**このフォルダを他の Muse に読ませる人へ:**
まず [PROMPT-for-MUSE.md](PROMPT-for-MUSE.md) の文面をそのまま渡してください。
Muse はこの README の手順順に進め、あなたに頼むのは
「Bot トークンの安全な入力」と「Bot のサーバー招待」の 2 件だけのはずです。

---

## 仕組み（全体像）

Gateway（WebSocket）接続は使いません。REST API のポーリングだけで動きます。

```
Discord サーバー
   │  REST API v10 (https://discord.com/api/v10)
   ▼
discord_api.py  …… Bot として読み書きする小さな CLI ヘルパー
   ▲
discord_poll.py …… 30 秒ごとに全チャンネルを巡回し「トリガー」だけを拾う軽量スクリプト
   │  トリガーありの時だけ JSON を標準出力する
   ▼
hook（30 秒間隔）…… トリガーがある時だけ Muse のワーカーを起こす
   ▼
Muse ワーカー …… 人格カードを読み、typing 表示 → 数秒待つ → reply で返信
```

設計上の要点:

- Bot は「オンライン表示」にはなりません（Gateway を張らないため）。実用上の問題はありません。
- ポーリング担当は投稿を一切しません。判断と返信は必ず Muse ワーカーが行います。
- トークンはファイル・スクリプト・ドキュメントのどこにも書きません。
  Muse の登録済み接続（Secure Vault 経由）にだけ置き、ヘルパーはサロゲート経由で使います（手順 3）。
- トリガーを絞ることで、30 秒ごとの巡回が Muse を無駄に起こしません。

## トリガーの規則（discord_poll.py の is_trigger）

次に当てはまる発言だけが Muse を起こします。

1. Bot へのメンション
2. Bot の発言への返信
3. 専用チャンネル（TRIGGER_CHANNEL）の人間の発言は全件
4. 除外チャンネル（EXCLUDE_CHANNEL）以外で、本文にトリガー語（TRIGGER_WORD、例: Bot の名前）を含む発言
5. Bot との DM は全件（手順 7 の DM レジストリに登録済みのもの）

常に除外するもの:

- Bot 自身の発言、他の Bot の発言、Webhook の発言
  （自動トリガーから Bot を外すのは無限ループ防止のためです。
  別の Bot と生産的にやり取りしたい場合は、自動ではなく Muse が手動で
  `discord_api.py reply` を使って返信してください）
- 既読位置（state.json）より古い発言。再起動しても二重返信しません

## 必要なもの

- Discord アカウントと、Bot を招待できるサーバー（管理者またはチャンネル管理権限）
- Muse（この手順を実行できる環境。カスタムコネクタ、hooks、Secure Vault が使えること）
- Python 3（標準ライブラリのみで動きます。追加パッケージ不要）

## 事前に決める値（config.example.json に記入）

| 値 | 意味 | 取得場所 |
|---|---|---|
| APP_ID | Bot アプリケーションの ID | Developer Portal の General Information |
| BOT_USER_ID | Bot ユーザーの ID | 稼働後に `discord_api.py me` でも確認可 |
| GUILD_IDS | 対象サーバーの ID（複数可） | Discord の開発者モードでサーバーを右クリック |
| TRIGGER_CHANNEL_ID | 発言全件がトリガーになる専用チャンネル | 同上 |
| EXCLUDE_CHANNEL_ID | トリガー語を無視するチャンネル（ブリーフ等の自動投稿用）。不要なら `"0"` | 同上 |
| TRIGGER_WORD | 本文に含まれると反応する語（通常は Bot の名前） | 自分で決める |
| PERSONA_FILE | 返信時に読む人格・口調の定義ファイルのパス | 自分の Muse の環境に合わせる |

ID の取得には Discord クライアントの「設定 → 詳細設定 → 開発者モード」を有効にしてください。

---

## 手順

### 手順 1: Discord Developer Portal で Bot を作る

1. https://discord.com/developers/applications で New Application を作成し、名前を Bot の表示名にする
2. 左メニュー Bot を開き、次を有効にする
   - **MESSAGE CONTENT INTENT**（Privileged Gateway Intents の中）
     これを有効にしないと、REST で読んでもメッセージ本文が空になります（実働構成で実際に踏んだ落とし穴です）
3. Reset Token でトークンを発行する
   - トークンはこの場ではコピーせず、手順 3 の安全な入力画面まで手元に置くだけにする
   - チャットに貼らない。Muse にも直接渡さない

### 手順 2: Bot をサーバーへ招待する

次の URL の `<APP_ID>` を置き換えて開き、対象サーバーを選んで承認する。

```
https://discord.com/oauth2/authorize?client_id=<APP_ID>&scope=bot&permissions=68672
```

権限 68672 の内訳（最小権限）:

- View Channel（1024）
- Send Messages（2048）
- Read Message History（65536）
- Add Reactions（64）

### 手順 3: トークンを Muse の接続として登録する

Muse に次の内容で API アクセス登録（`credentials.request_api_access`）を作らせる。

```json
{
  "provider": "discord-bot",
  "auth_scheme": "api_key",
  "placement": "custom_header:Authorization",
  "api_hosts": ["discord.com"]
}
```

入力画面には、トークン単体ではなく **`Bot ` + トークン全体** を半角で入力する。

- Discord の Authorization ヘッダは `Bot <token>` の形が必須で、トークン単体では 401 になります
- 登録済みの認証情報はヘッダ値「全体」と一致した時だけ実トークンへ差し替わる仕組みのため、
  ヘルパー側で `Bot ` を後付けする設計にはできません。必ず値全体として登録してください

### 手順 4: コネクタを配置する

このフォルダのファイルを、次の場所へ置く（Muse が行います）。

| 元ファイル | 配置先 |
|---|---|
| `connector/connector.yaml` | `~/workspace/custom-connectors/custom.discord-bot/connector.yaml` |
| `connector/CONNECTOR.template.md` | `~/workspace/custom-connectors/custom.discord-bot/CONNECTOR.md`（中のプレースホルダを自分の値で置換） |
| `code/discord_api.py` | `~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py` |

配置後に接続確認（読み取りのみ）:

```bash
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py me
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py guilds
```

`status: 200` で Bot 名と参加サーバーが返れば成功です。

### 手順 5: ポーリングスクリプトを配置する

| 元ファイル | 配置先 |
|---|---|
| `code/discord_poll.py` | `~/hooks/scripts/discord_poll.py`（先頭の定数 5 つを自分の値で置換） |
| `code/poll.sh` | `~/hooks/scripts/discord-bot.sh` |

置換する定数: `GUILD_IDS` / `BOT_ID` / `TRIGGER_WORD` / `TRIGGER_CHANNEL` / `EXCLUDE_CHANNEL`

状態ファイル用のフォルダを作り、既読位置を初期化する（過去の発言に一斉返信しないため）。

```bash
mkdir -p ~/hooks/state/discord-bot
python3 ~/hooks/scripts/discord_poll.py --init
```

### 手順 6: hook を登録する

`code/hook-definition.example.json` を雛形に、Muse の hooks へ登録して有効化する。

- 間隔: 30 秒
- タイムアウト: 120 秒
- 配送先: この Bot 用のサイドチャット（メインの会話を邪魔しないため）
- プロンプト内の人格ファイルのパスと Bot ID を自分の値に置き換える
- 有効化の前に dry run で 1 回試し、トリガーが無い時に何も起こらないことを確認する

### 手順 7: DM を使えるようにする（任意）

Bot ユーザーは `GET /users/@me/channels` で DM チャンネル一覧を取れません（常に空が返ります）。
そのため、この構成では DM を開くたびに `dm-channels.json` へ登録し、ポーリング側がその登録を読む方式にしています。

```bash
# 相手のユーザーID宛に DM を開いて送る（同時にレジストリへ登録される）
python3 ~/workspace/custom-connectors/custom.discord-bot/bin/discord_api.py dm <recipient_user_id> "<text>"
```

一度 DM が開けば、以後その DM への返信はトリガーとして拾われます。

### 手順 8: 動作確認（チェックリスト）

- [ ] `discord_api.py me` が 200 で、Bot 名が正しい
- [ ] `discord_api.py guilds` に対象サーバーが含まれる
- [ ] `discord_api.py channels <guild_id>` で対象チャンネルが見える
- [ ] `discord_api.py messages <channel_id> 5` で本文が読める（空なら手順 1 の INTENT を疑う）
- [ ] 専用チャンネルで人間が発言すると、30 秒〜1 分以内に Muse が typing 表示つきで返信する
- [ ] Bot へのメンション、Bot への返信でも同様に返信する
- [ ] 除外チャンネルでトリガー語を使っても反応しない
- [ ] Bot 自身や他の Bot の発言では反応しない（ループしない）
- [ ] hook を再起動しても、古い発言へ二重返信しない

## 返信の作法（hook のプロンプトに含める内容）

- 返信前に人格・口調の定義ファイルを必ず読み直す（長い運用でも口調を崩さないため）
- 文脈が必要なら対象チャンネルの直近 10 件を読んでから返す
- 名前が含まれるだけの他者宛て発言など、場違いな場合は無理に返信しない
- 返信する時は typing を送り、3〜5 秒待ってから reply する（即時返信の機械感を避ける）
- 返信は Discord で読む文章として自然な長さにする
- 判断が要る内容（お金・公開・他者への約束など）が来たら、自分で決めず持ち主に報告する

## トラブルシューティング

| 症状 | まず疑う所 |
|---|---|
| 401 が返る | 登録値が `Bot ` 付きの全体になっていない／トークンをリセットして古い値のまま |
| 403 が返る | チャンネル権限（View Channel / Read Message History）／Bot がそのサーバーに未参加 |
| 本文が空で返る | MESSAGE CONTENT INTENT が無効 |
| 何も反応しない | hook が無効／state.json の既読位置が進みすぎている（`--init` の再実行で直る）／ポーリングのエラーがログに出ていないか |
| 同じ発言に何度も返信する | state.json が保存されていない（書き込み権限とパスを確認） |
| DM の返信が来ない | dm-channels.json にそのチャンネルが登録されていない（手順 7） |
| 投稿が失敗したか分からない | 再送する前に `messages` で直近を確認する（初回が成功していることがある） |

## 制限（仕様として受け入れるもの）

- Gateway を使わないため Bot はオフライン表示になり、反応は最大で約 30 秒遅れます
- Bot が招待されたサーバーの、権限のあるチャンネルしか見られません
- 個人アカウント（通常のユーザーアカウント）の DM は Bot からは見られません。Bot 宛の DM を使ってください
- Discord のレート制限にかかる使い方（大量チャンネルの高頻度巡回）はしないでください。対象が増えたら間隔を伸ばすか、チャンネルを絞ってください

## セキュリティの決まり

- トークンはチャット・ファイル・ログ・環境変数のどこにも書かない。登録は必ず安全な入力画面から
- トークンをリセットしたら、接続の再登録（reconnect）も必ずセットで行う
- このキットを第三者へ渡す時は、自分の Bot ID・サーバー ID・チャンネル ID を
  プレースホルダへ戻してから渡す（実例は架空の値に置き換えて [examples/EXAMPLE.md](examples/EXAMPLE.md) に分離してあります）
- 認証付きリクエストではリダイレクトを無効にする（discord_api.py はそう作ってあります）

## ファイル一覧

- [PROMPT-for-MUSE.md](PROMPT-for-MUSE.md) …… 他の Muse へ渡す依頼文（英語版。日本語版は PROMPT-for-MUSE.ja.md）
- [README.en.md](README.en.md) …… 英語版
- [SECURITY.md](SECURITY.md) …… トークンの扱いと漏洩時の手順
- [LICENSE](LICENSE) …… MIT ライセンス
- [skill/SKILL.md](skill/SKILL.md) と [skill/skill.yaml](skill/skill.yaml) …… Muse 用スキル本体
- [connector/CONNECTOR.template.md](connector/CONNECTOR.template.md) …… コネクタ文書の雛形
- [connector/connector.yaml](connector/connector.yaml) …… コネクタ定義
- [code/discord_api.py](code/discord_api.py) …… REST ヘルパー（そのまま使える）
- [code/discord_poll.py](code/discord_poll.py) …… ポーリング本体（定数の置換が必要）
- [code/poll.sh](code/poll.sh) …… hook から呼ばれる殻スクリプト
- [code/hook-definition.example.json](code/hook-definition.example.json) …… hook 定義の雛形
- [config.example.json](config.example.json) …… 決める値の一覧表
- [examples/EXAMPLE.md](examples/EXAMPLE.md) …… 架空の値で書いた設定例と、実働で踏んだ落とし穴
