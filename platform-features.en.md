[English](platform-features.en.md) | [简体中文](platform-features.md) | [繁體中文](platform-features.zh-TW.md) | [日本語](platform-features.ja.md) | [Русский](platform-features.ru.md)

# Minecraft Platform Features

MinecraftAdapter is a Minecraft Java Edition server adapter based on the RCON protocol, supporting command execution, message sending, and log event listening.

---

## Document Info

- Module version: 0.1.4
- Maintainer: ErisPulse
- Last updated: 2026-12-11

## Basics

- Platform: Minecraft Java Edition server bot (via the RCON remote console)
- Adapter name: MinecraftAdapter
- Multi-server: supported (one server per account, automatic reconnect on disconnect)
- Connection: RCON TCP long connection (keepalive + exponential-backoff reconnect)
- Authentication: RCON password (rcon.password in server.properties)
- Event listening: log tail (optional; chat/join/leave)
- Chain modifiers: `.At()` etc. supported
- OneBot12 compatibility: text segments only (RCON cannot send media)

## Server Prerequisites

`server.properties`:

```properties
enable-rcon=true
rcon.port=25575
rcon.password=your_rcon_password
```

## Configuration

```toml
[MinecraftAdapter.accounts.default]
host = "127.0.0.1"             # RCON server address
port = 25575                   # RCON port
password = "your_rcon_password"
bot_id = ""                    # empty defaults to the account name
enable_log_tail = false        # enable log listening (chat/join/leave events)
log_path = "logs/latest.log"   # log file path
poll_interval = 1.0            # log scan interval (seconds)
enabled = true
```

**Configuration keys (per account):**

- `host` / `port` / `password`: RCON endpoint (required)
- `bot_id`: bot identifier in events (defaults to the account name); also the `group_id` for server-wide broadcasts
- `enable_log_tail`: log event switch (off by default). When off the adapter is in pure command mode (send only, no events produced)
- `log_path`: log file path. Requires the adapter to run **on the same machine** as the server, or the log directory to be mounted; log rotation is supported (read position resets automatically after latest.log rotates)
- `poll_interval`: log scan interval (seconds, minimum 0.2)

## Standardization Alignment

This section describes the adapter's alignment with the ErisPulse standardization spec. See the SDK document "API Response Spec" (`docs/zh-CN/standards/api-response.md`) for details.

### Api.Using() account routing fix (0.1.2)

`Api` DSL methods previously did not correctly consume the account specified by `Using()`; this is now fixed: both the `_account_id` passed via explicit `Using()` and the event-chain `api_context` (the event's source account) route correctly to the corresponding server's runtime, falling back to the first account when absent.

### Top-level message_id on message events

Message events carry a top-level `message_id` field (UUID; tellraw/say have no real message ID, so this is a generated message identifier).

### Join/leave event detail_type standardization (0.1.2)

Player join/leave events' `detail_type` is standardized from `server_joined` / `server_left` to `group_member_increase` / `group_member_decrease`; the original type is kept in `sub_type`:

| Original type | Standardized detail_type | sub_type |
|----------|-------------------|----------|
| server_joined | `group_member_increase` | `server_joined` |
| server_left | `group_member_decrease` | `server_left` |

### Extension action standardization (0.1.2)

Extension actions provide platform-prefixed call forms; legacy method names remain compatible:

- `Api.call("minecraft.get_player_list")` / `call_api("minecraft.get_player_list")` (legacy `get_player_list` kept)
- `Api.call("minecraft.exec", command="...")` / `call_api("minecraft.exec", ...)` (legacy `exec` kept)

### Meta-action standardization

- `data` of `get_self_info` contains the standard fields: `user_id` / `user_name` / `user_displayname` and `host`
- `get_version` returns `{"impl": "ErisPulse-MinecraftAdapter", "version": "...", "onebot_version": "12"}`
- `get_supported_actions` returns the list of supported action names

### Other

- `call_api` accepts both the standard field `account_id` and the legacy field name `_account_id` (standard name takes priority); the framework ApiDSL adapts automatically

## Sending Messages

All send methods return a Task; awaiting it yields the standard response (see "Return Value Format").

### Basic Sending

```python
from ErisPulse import sdk
mc = sdk.adapter.get("minecraft")

# Single-player message (tellraw plain text)
await mc.Send.To("user", "Steve").Text("Hello Steve")

# Server-wide broadcast (say)
await mc.Send.To("server", "myserver").Text("Server broadcast")
```

### Chain Modifiers

```python
# @player (rendered inline as the player name in tellraw)
await mc.Send.To("server", "myserver").At("Steve").Text(" look at this")
```

### Multi-Server Sending

```python
await mc.Send.Using("server2").To("server", "s2").Text("From the second server")
```

### Supported and Unsupported Message Segments

| Segment | Supported | Description |
|----|------|------|
| `text` | Yes | Concatenated, then converted to tellraw / say by target type |
| `mention` | Yes | Rendered inline as the player name |
| `reply` | Partial | Accepted, but Minecraft has no quote display |
| `image` / `audio` / `video` / `file` | No | Returns `retcode=10002` listing the segment types |

### Target Types

| target_type | Behavior |
|-------------|------|
| `user` | `tellraw <player> {"text":"..."}` visible only to that player |
| `server` / `group` | `say <content>` server-wide broadcast (group_id is bot_id) |

## Standard API Actions (Api)

```python
from ErisPulse import sdk
mc = sdk.adapter.get("minecraft")

# Online player list (parses the list command output)
result = await mc.Api.get_player_list()       # {"players": ["Steve", "Alex"], "raw": "..."}
# The prefixed extension action form also works
result = await mc.Api.call("minecraft.get_player_list")

# Connection status
result = await mc.Api.get_status()            # {"status": "ok", "connected": true}

# Server identity
result = await mc.Api.get_self_info()         # {user_id, user_name, host}

# Version
result = await mc.Api.get_version()

# Multi-server
result = await mc.Api.Using("server2").get_player_list()
```

### Supported Standard Actions

| Method | Description | Data source |
|------|------|---------|
| `get_status()` | RCON connection status | Local |
| `get_self_info()` | Server identity (bot_id/account name/host:port) | Local |
| `get_player_list()` | Online player list (parses `list` command output; extension name `minecraft.get_player_list`) | RCON |
| `get_version()` | Adapter version (impl/version/onebot_version) | Local |
| `get_supported_actions()` | List of supported action names | Local |

### Platform Extension Actions

Execute any RCON command via `Api.exec(cmd)` (equivalent to `call_api("minecraft.exec", command=...)`; legacy name `exec` kept for compatibility):

```python
# Whitelist management
await mc.Api.exec("whitelist add Alex")
await mc.Api.exec("whitelist remove Alex")

# Server management
await mc.Api.exec("time set day")
await mc.Api.exec("weather clear")
await mc.Api.exec("op Alex")
await mc.Api.exec("kick Steve")

# Data and scoreboards
await mc.Api.exec("scoreboard objectives add kills deathCount")
```

> **Security reminder**: `Api.exec` has full server console permissions (including stop/deop etc.); do not expose unauthenticated entries to untrusted callers.

### Unsupported Standard Actions

The following standard actions have no corresponding RCON capability; calls return `retcode=10002` or `33001` (not connected):

- `delete_message` (Minecraft has no message recall)
- `get_friend_list` / `get_group_list` (use `get_player_list` instead)

### Generic Action Entry

```python
# send_message: equivalent to the Send chain
result = await mc.call_api(
    "send_message",
    account_id="default",
    target_type="user", target_id="Steve",
    message=[{"type": "text", "data": {"text": "hi"}}],
)
```

## Send Method Return Value

```python
{
    "status": "ok",                  # ok / failed
    "retcode": 0,                    # 0 success; 33001 not connected/execution failed; 10002 unsupported
    "data": {"command_output": "..."},  # RCON command echo
    "self": {"platform": "minecraft", "user_id": "mc1"},
    "message_id": "uuid",            # Generated message identifier (tellraw/say have no real message ID)
    "message": "",
    "minecraft_raw": {"output": "..."}
}
```

## Event Types (enable_log_tail = true)

Check `platform == "minecraft"` before using this platform's features. **The RCON protocol cannot receive chat events** (a pure request-response protocol); the event surface relies on log listening.

### Event Mapping

| Server log line | Adapter event | Description |
|--------------|--------------|------|
| `[12:34:56] [...]: <Steve> hello` | message (`detail_type: server`) | Player chat |
| `[12:35:00] [...]: Alex joined the game` | notice (`detail_type: group_member_increase`, `sub_type: server_joined`) | Player join |
| `[12:36:00] [...]: Alex left the game` | notice (`detail_type: group_member_decrease`, `sub_type: server_left`) | Player leave |

### Event Field Example

```python
# Chat
{
  "id": "uuid",
  "time": 1793277000,
  "type": "message",
  "detail_type": "server",
  "platform": "minecraft",
  "self": {"platform": "minecraft", "user_id": "mc1", "user_name": "mc1", "account_id": "default"},
  "user_id": "Steve",                      # Player name
  "message": [{"type": "text", "data": {"text": "Hello world"}}],
  "alt_message": "Hello world",
  "group_id": "mc1",                       # bot_id
  "minecraft_raw": {"line": "[12:34:56] [Server thread/INFO]: <Steve> Hello world"},
  "minecraft_raw_type": "log_line"
}

# Join (notice)
{
  "type": "notice",
  "detail_type": "group_member_increase",  # Leave is group_member_decrease
  "sub_type": "server_joined",             # Original type kept in sub_type (leave is server_left)
  "user_id": "Alex",
  "operator_id": "Alex",
  "group_id": "mc1",
  "minecraft_raw": {"line": "..."},
  "minecraft_raw_type": "log_line"
}
```

### Echo Deduplication

The echo of `say` / `tellraw` commands is also written to the log. The adapter records a content fingerprint when sending (30-second window); when identical content appears in the log, emission is skipped, preventing the bot's own messages from looping back as received events.

## Notes

1. **RCON cannot receive chat events**: a protocol limitation (pure request-response); the event surface requires log listening to be enabled
2. **Log path reachability**: the adapter runs on the same machine as the server, or the log directory is mounted (mount `logs/` in container scenarios)
3. **Log format**: relies on the default format of vanilla / mainstream servers (Paper, Fabric, etc.); plugins that change the log format (e.g. custom chat plugins) may not be parseable
4. **RCON concurrency limit**: Minecraft RCON processes a single connection serially; the adapter has a built-in lock and keepalive (empty command every 30 seconds)
5. **Echo dedup window**: identical content is emitted only once within 30 seconds
6. **Security**: `Api.exec` has console-level permissions; do not expose it to untrusted callers
