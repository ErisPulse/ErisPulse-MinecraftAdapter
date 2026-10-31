[English](platform-features.en.md) | [简体中文](platform-features.md) | [繁體中文](platform-features.zh-TW.md) | [日本語](platform-features.ja.md) | [Русский](platform-features.ru.md)

# Minecraft プラットフォーム機能ドキュメント

MinecraftAdapter は RCON プロトコルベースの Minecraft Java Edition サーバーアダプターで、コマンド実行・メッセージ送信・ログイベント監視に対応する。

---

## ドキュメント情報

- 対応モジュールバージョン: 0.1.4
- メンテナー: ErisPulse
- 最終更新: 2026-12-11

## 基本情報

- プラットフォーム概要：Minecraft Java Edition サーバーボット（RCON リモートコンソール経由）
- アダプター名：MinecraftAdapter
- マルチサーバー：対応（アカウントごとに 1 台のサーバー、切断時は自動再接続）
- 接続方式：RCON TCP 長時間接続（キープアライブ + 指数バックオフ再接続）
- 認証方式：RCON パスワード（server.properties の rcon.password）
- イベント監視：ログ tail（任意、チャット/参加/退出）
- チェーン修飾：`.At()` などのチェーン修飾メソッドに対応
- OneBot12 互換：text セグメントのみ（RCON はメディアを送信できない）

## サーバー事前設定

`server.properties`：

```properties
enable-rcon=true
rcon.port=25575
rcon.password=your_rcon_password
```

## 設定

```toml
[MinecraftAdapter.accounts.default]
host = "127.0.0.1"             # RCON サーバーアドレス
port = 25575                   # RCON ポート
password = "your_rcon_password"
bot_id = ""                    # 空ならアカウント名がデフォルト
enable_log_tail = false        # ログ監視を有効化（チャット/参加/退出イベント）
log_path = "logs/latest.log"   # ログファイルパス
poll_interval = 1.0            # ログスキャン間隔（秒）
enabled = true
```

**設定項目の説明（アカウントごと）：**

- `host` / `port` / `password`：RCON エンドポイント（必須）
- `bot_id`：イベント内のボット識別子（デフォルトはアカウント名）。全サーバーブロードキャストの `group_id` も兼ねる
- `enable_log_tail`：ログイベントスイッチ（デフォルトは無効）。無効時はアダプターは純コマンドモード（送信のみ、イベントは生成しない）
- `log_path`：ログファイルパス。アダプターがサーバーと**同一マシンで実行**されているか、ログディレクトリがマウントされている必要がある；ログローテーションに対応（latest.log のローテーション後に読み取り位置を自動リセット）
- `poll_interval`：ログスキャン間隔（秒、最小 0.2）

## 標準化アラインメント

本節はアダプターの ErisPulse 標準化仕様とのアラインメント動作を説明する。仕様の詳細は SDK ドキュメント《API レスポンス仕様》（`docs/zh-CN/standards/api-response.md`）を参照。

### Api.Using() アカウントルーティング修正（0.1.2）

`Api` DSL の各メソッドは以前 `Using()` で指定したアカウントを正しく消費していなかったが、修正済み：明示的な `Using()` で渡された `_account_id` とイベントチェーンの `api_context`（イベントの送信元アカウント）のいずれも対応サーバーの runtime に正しくルーティングされ、省略時は先頭アカウントにフォールバックする。

### メッセージイベントへのトップレベル message_id 補完

メッセージイベントにトップレベル `message_id` フィールドを補完（UUID；tellraw/say に実際のメッセージ ID はないため、生成されたメッセージ識別子）。

### 参加/退出イベント detail_type 標準化（0.1.2）

プレイヤー参加/退出イベントの `detail_type` を `server_joined` / `server_left` から `group_member_increase` / `group_member_decrease` に標準化。元のタイプは `sub_type` に保持：

| 元のタイプ | 標準化 detail_type | sub_type |
|----------|-------------------|----------|
| server_joined | `group_member_increase` | `server_joined` |
| server_left | `group_member_decrease` | `server_left` |

### 拡張アクション標準化（0.1.2）

拡張アクションはプラットフォームプレフィックス付きの呼び出し形式を提供。旧メソッド名は互換維持：

- `Api.call("minecraft.get_player_list")` / `call_api("minecraft.get_player_list")`（旧 `get_player_list` 維持）
- `Api.call("minecraft.exec", command="...")` / `call_api("minecraft.exec", ...)`（旧 `exec` 維持）

### メタアクション標準化

- `get_self_info` の `data` は標準フィールドを含む：`user_id` / `user_name` / `user_displayname` および `host`
- `get_version` は `{"impl": "ErisPulse-MinecraftAdapter", "version": "...", "onebot_version": "12"}` を返す
- `get_supported_actions` は対応アクション名のリストを返す

### その他

- `call_api` は標準フィールド `account_id` と旧フィールド名 `_account_id` の両方を受け付ける（標準名が優先）；フレームワーク ApiDSL が自動適応

## メッセージ送信

すべての送信メソッドは Task を返し、await すると標準レスポンスが得られる（「戻り値形式」参照）。

### 基本送信

```python
from ErisPulse import sdk
mc = sdk.adapter.get("minecraft")

# 個人メッセージ（tellraw プレーンテキスト）
await mc.Send.To("user", "Steve").Text("Hello Steve")

# 全サーバーブロードキャスト（say）
await mc.Send.To("server", "myserver").Text("サーバーブロードキャスト")
```

### チェーン修飾メソッド

```python
# @プレイヤー（tellraw 内でプレイヤー名としてインラインレンダリング）
await mc.Send.To("server", "myserver").At("Steve").Text(" これを見て")
```

### マルチサーバー送信

```python
await mc.Send.Using("server2").To("server", "s2").Text("2 台目のサーバーから")
```

### 対応・非対応のメッセージセグメント

| セグメント | 対応 | 説明 |
|----|------|------|
| `text` | 対応 | 連結後、ターゲットタイプに応じて tellraw / say に変換 |
| `mention` | 対応 | プレイヤー名としてインラインレンダリング |
| `reply` | 部分対応 | 受け付けるが Minecraft に引用表示はない |
| `image` / `audio` / `video` / `file` | 非対応 | `retcode=10002` を返しセグメントタイプを列挙 |

### ターゲットタイプ

| target_type | 動作 |
|-------------|------|
| `user` | `tellraw <プレイヤー名> {"text":"..."}` そのプレイヤーにのみ表示 |
| `server` / `group` | `say <内容>` 全サーバーブロードキャスト（group_id は bot_id） |

## 標準 API アクション（Api）

```python
from ErisPulse import sdk
mc = sdk.adapter.get("minecraft")

# オンラインプレイヤーリスト（list コマンド出力を解析）
result = await mc.Api.get_player_list()       # {"players": ["Steve", "Alex"], "raw": "..."}
# プレフィックス付き拡張アクション形式も使用可能
result = await mc.Api.call("minecraft.get_player_list")

# 接続状態
result = await mc.Api.get_status()            # {"status": "ok", "connected": true}

# サーバーアイデンティティ
result = await mc.Api.get_self_info()         # {user_id, user_name, host}

# バージョン
result = await mc.Api.get_version()

# マルチサーバー
result = await mc.Api.Using("server2").get_player_list()
```

### 対応する標準アクション

| メソッド | 説明 | データソース |
|------|------|---------|
| `get_status()` | RCON 接続状態 | ローカル |
| `get_self_info()` | サーバーアイデンティティ（bot_id/アカウント名/host:port） | ローカル |
| `get_player_list()` | オンラインプレイヤーリスト（`list` コマンド出力を解析；拡張名 `minecraft.get_player_list`） | RCON |
| `get_version()` | アダプターバージョン（impl/version/onebot_version） | ローカル |
| `get_supported_actions()` | 対応アクション名のリスト | ローカル |

### プラットフォーム拡張アクション

`Api.exec(cmd)` で任意の RCON コマンドを実行（`call_api("minecraft.exec", command=...)` と等価；旧名 `exec` は互換維持）：

```python
# ホワイトリスト管理
await mc.Api.exec("whitelist add Alex")
await mc.Api.exec("whitelist remove Alex")

# サーバー管理
await mc.Api.exec("time set day")
await mc.Api.exec("weather clear")
await mc.Api.exec("op Alex")
await mc.Api.exec("kick Steve")

# データとスコアボード
await mc.Api.exec("scoreboard objectives add kills deathCount")
```

> **セキュリティ注意**：`Api.exec` はサーバーコンソールの完全な権限を持つ（stop/deop などを含む）。未認証の入口を信頼できない呼び出し元に公開しないこと。

### 非対応の標準アクション

以下の標準アクションは RCON に対応能力がなく、呼び出しは `retcode=10002` または `33001`（未接続）を返す：

- `delete_message`（Minecraft にメッセージ撤回はない）
- `get_friend_list` / `get_group_list`（`get_player_list` で代替）

### 汎用アクション入口

```python
# send_message：Send チェーンと等価
result = await mc.call_api(
    "send_message",
    account_id="default",
    target_type="user", target_id="Steve",
    message=[{"type": "text", "data": {"text": "hi"}}],
)
```

## 送信メソッドの戻り値

```python
{
    "status": "ok",                  # ok / failed
    "retcode": 0,                    # 0 成功；33001 未接続/実行失敗；10002 非対応
    "data": {"command_output": "..."},  # RCON コマンドエコー
    "self": {"platform": "minecraft", "user_id": "mc1"},
    "message_id": "uuid",            # 生成されたメッセージ識別子（tellraw/say に実際のメッセージ ID はない）
    "message": "",
    "minecraft_raw": {"output": "..."}
}
```

## イベントタイプ（enable_log_tail = true）

本平台の機能を使う前に `platform == "minecraft"` の検出が必要。**RCON プロトコルではチャットイベントを受信できない**（純粋なリクエスト-レスポンスプロトコル）。イベント面はログ監視に依存する。

### イベントマッピング

| サーバーログ行 | Adapter イベント | 説明 |
|--------------|--------------|------|
| `[12:34:56] [...]: <Steve> こんにちは` | message（`detail_type: server`） | プレイヤーチャット |
| `[12:35:00] [...]: Alex joined the game` | notice（`detail_type: group_member_increase`、`sub_type: server_joined`） | プレイヤー参加 |
| `[12:36:00] [...]: Alex left the game` | notice（`detail_type: group_member_decrease`、`sub_type: server_left`） | プレイヤー退出 |

### イベントフィールド例

```python
# チャット
{
  "id": "uuid",
  "time": 1793277000,
  "type": "message",
  "detail_type": "server",
  "platform": "minecraft",
  "self": {"platform": "minecraft", "user_id": "mc1", "user_name": "mc1", "account_id": "default"},
  "user_id": "Steve",                      # プレイヤー名
  "message": [{"type": "text", "data": {"text": "ハローワールド"}}],
  "alt_message": "ハローワールド",
  "group_id": "mc1",                       # bot_id
  "minecraft_raw": {"line": "[12:34:56] [Server thread/INFO]: <Steve> ハローワールド"},
  "minecraft_raw_type": "log_line"
}

# 参加（notice）
{
  "type": "notice",
  "detail_type": "group_member_increase",  # 退出は group_member_decrease
  "sub_type": "server_joined",             # 元のタイプは sub_type に保持（退出は server_left）
  "user_id": "Alex",
  "operator_id": "Alex",
  "group_id": "mc1",
  "minecraft_raw": {"line": "..."},
  "minecraft_raw_type": "log_line"
}
```

### エコー重複排除

`say` / `tellraw` コマンドのエコーもログに書き込まれる。アダプターは送信時に内容フィンガープリントを記録し（30 秒ウィンドウ）、ログに同一内容が現れた場合は発行をスキップする。これにより bot が送信したメッセージが受信イベントとしてループバックするのを防ぐ。

## 注意事項

1. **RCON はチャットイベントを受信できない**：プロトコル自体の制約（純粋なリクエスト-レスポンス）。イベント面にはログ監視の有効化が必須
2. **ログパスの到達性**：アダプターはサーバーと同一マシンで実行するか、ログディレクトリをマウントする（コンテナシナリオでは `logs/` をマウント）
3. **ログ形式**：vanilla / 主要サーバー（Paper、Fabric など）のデフォルト形式に依存；ログ形式を変更するプラグイン（カスタム chat プラグインなど）は解析できない場合がある
4. **RCON 並行制限**：Minecraft RCON は単一接続でシリアル処理；アダプターはロックとキープアライブ（30 秒ごとの空コマンド）を内蔵
5. **エコー重複排除ウィンドウ**：30 秒以内の同一内容は 1 回のみ発行
6. **セキュリティ**：`Api.exec` はコンソールレベルの権限を持つ。信頼できない呼び出し元に公開しないこと
