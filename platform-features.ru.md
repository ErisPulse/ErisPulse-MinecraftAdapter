[English](platform-features.en.md) | [简体中文](platform-features.md) | [繁體中文](platform-features.zh-TW.md) | [日本語](platform-features.ja.md) | [Русский](platform-features.ru.md)

# Документация по возможностям платформы Minecraft

MinecraftAdapter — адаптер сервера Minecraft Java Edition на протоколе RCON, поддерживающий выполнение команд, отправку сообщений и прослушивание событий лога.

---

## Информация о документе

- Версия модуля: 0.1.4
- Сопровождающий: ErisPulse
- Последнее обновление: 2026-12-11

## Основные сведения

- Платформа: бот сервера Minecraft Java Edition (через удалённую консоль RCON)
- Имя адаптера: MinecraftAdapter
- Мультисервер: поддерживается (один сервер на аккаунт, автоматическое переподключение при обрыве)
- Подключение: длительное TCP-соединение RCON (keepalive + переподключение с экспоненциальной задержкой)
- Аутентификация: пароль RCON (rcon.password в server.properties)
- Прослушивание событий: tail лога (необязательно; чат/вход/выход)
- Цепные модификаторы: поддерживаются `.At()` и др.
- Совместимость с OneBot12: только сегменты text (RCON не может отправлять медиа)

## Предварительная настройка сервера

`server.properties`:

```properties
enable-rcon=true
rcon.port=25575
rcon.password=your_rcon_password
```

## Конфигурация

```toml
[MinecraftAdapter.accounts.default]
host = "127.0.0.1"             # Адрес сервера RCON
port = 25575                   # Порт RCON
password = "your_rcon_password"
bot_id = ""                    # пусто — по умолчанию имя аккаунта
enable_log_tail = false        # включить прослушивание лога (события чата/входа/выхода)
log_path = "logs/latest.log"   # путь к файлу лога
poll_interval = 1.0            # интервал сканирования лога (секунды)
enabled = true
```

**Описание параметров (для каждого аккаунта):**

- `host` / `port` / `password`: конечная точка RCON (обязательно)
- `bot_id`: идентификатор бота в событиях (по умолчанию имя аккаунта); также `group_id` для общесерверных трансляций
- `enable_log_tail`: переключатель событий лога (по умолчанию выключен). Когда выключен, адаптер работает в чисто командном режиме (только отправка, события не генерируются)
- `log_path`: путь к файлу лога. Требуется, чтобы адаптер работал **на той же машине**, что и сервер, либо каталог лога был смонтирован; поддерживается ротация лога (позиция чтения автоматически сбрасывается после ротации latest.log)
- `poll_interval`: интервал сканирования лога (секунды, минимум 0.2)

## Выравнивание по стандарту

Этот раздел описывает выравнивание адаптера со спецификацией стандартизации ErisPulse. Подробности — в документе SDK «Спецификация ответа API» (`docs/zh-CN/standards/api-response.md`).

### Исправление маршрутизации аккаунтов Api.Using() (0.1.2)

Методы `Api` DSL ранее некорректно использовали аккаунт, заданный через `Using()`; теперь исправлено: и `_account_id`, переданный явным `Using()`, и `api_context` цепочки событий (аккаунт-источник события) корректно маршрутизируются к runtime соответствующего сервера; при отсутствии — откат к первому аккаунту.

### Top-level message_id в событиях сообщений

События сообщений дополнены полем верхнего уровня `message_id` (UUID; у tellraw/say нет реального ID сообщения, поэтому это сгенерированный идентификатор сообщения).

### Стандартизация detail_type событий входа/выхода (0.1.2)

`detail_type` событий входа/выхода игрока стандартизован с `server_joined` / `server_left` на `group_member_increase` / `group_member_decrease`; исходный тип сохраняется в `sub_type`:

| Исходный тип | Стандартизованный detail_type | sub_type |
|----------|-------------------|----------|
| server_joined | `group_member_increase` | `server_joined` |
| server_left | `group_member_decrease` | `server_left` |

### Стандартизация расширенных действий (0.1.2)

Расширенные действия предоставляют формы вызова с префиксом платформы; устаревшие имена методов сохраняются для совместимости:

- `Api.call("minecraft.get_player_list")` / `call_api("minecraft.get_player_list")` (устаревшее `get_player_list` сохранено)
- `Api.call("minecraft.exec", command="...")` / `call_api("minecraft.exec", ...)` (устаревшее `exec` сохранено)

### Стандартизация мета-действий

- `data` в `get_self_info` содержит стандартные поля: `user_id` / `user_name` / `user_displayname` и `host`
- `get_version` возвращает `{"impl": "ErisPulse-MinecraftAdapter", "version": "...", "onebot_version": "12"}`
- `get_supported_actions` возвращает список имён поддерживаемых действий

### Прочее

- `call_api` принимает и стандартное поле `account_id`, и устаревшее имя `_account_id` (стандартное имя в приоритете); ApiDSL фреймворка адаптируется автоматически

## Отправка сообщений

Все методы отправки возвращают Task; await даёт стандартный ответ (см. «Формат возвращаемого значения»).

### Базовая отправка

```python
from ErisPulse import sdk
mc = sdk.adapter.get("minecraft")

# Сообщение одному игроку (tellraw, простой текст)
await mc.Send.To("user", "Steve").Text("Hello Steve")

# Общесерверная трансляция (say)
await mc.Send.To("server", "myserver").Text("Серверная трансляция")
```

### Цепные модификаторы

```python
# @игрок (в tellraw отображается встроенно как имя игрока)
await mc.Send.To("server", "myserver").At("Steve").Text(" посмотри на это")
```

### Отправка с несколькими серверами

```python
await mc.Send.Using("server2").To("server", "s2").Text("Со второго сервера")
```

### Поддерживаемые и неподдерживаемые сегменты сообщений

| Сегмент | Поддержка | Описание |
|----|------|------|
| `text` | Да | Объединяется, затем преобразуется в tellraw / say по типу цели |
| `mention` | Да | Отображается встроенно как имя игрока |
| `reply` | Частично | Принимается, но в Minecraft нет отображения цитат |
| `image` / `audio` / `video` / `file` | Нет | Возвращает `retcode=10002` с перечислением типов сегментов |

### Типы целей

| target_type | Поведение |
|-------------|------|
| `user` | `tellraw <игрок> {"text":"..."}` видно только этому игроку |
| `server` / `group` | `say <содержимое>` общесерверная трансляция (group_id — это bot_id) |

## Стандартные действия API (Api)

```python
from ErisPulse import sdk
mc = sdk.adapter.get("minecraft")

# Список игроков онлайн (разбор вывода команды list)
result = await mc.Api.get_player_list()       # {"players": ["Steve", "Alex"], "raw": "..."}
# Также доступна форма расширенного действия с префиксом
result = await mc.Api.call("minecraft.get_player_list")

# Состояние соединения
result = await mc.Api.get_status()            # {"status": "ok", "connected": true}

# Идентичность сервера
result = await mc.Api.get_self_info()         # {user_id, user_name, host}

# Версия
result = await mc.Api.get_version()

# Мультисервер
result = await mc.Api.Using("server2").get_player_list()
```

### Поддерживаемые стандартные действия

| Метод | Описание | Источник данных |
|------|------|---------|
| `get_status()` | Состояние соединения RCON | Локально |
| `get_self_info()` | Идентичность сервера (bot_id/имя аккаунта/host:port) | Локально |
| `get_player_list()` | Список игроков онлайн (разбор вывода команды `list`; расширенное имя `minecraft.get_player_list`) | RCON |
| `get_version()` | Версия адаптера (impl/version/onebot_version) | Локально |
| `get_supported_actions()` | Список имён поддерживаемых действий | Локально |

### Расширенные действия платформы

Выполнение любой команды RCON через `Api.exec(cmd)` (эквивалент `call_api("minecraft.exec", command=...)`; устаревшее имя `exec` сохранено для совместимости):

```python
# Управление белым списком
await mc.Api.exec("whitelist add Alex")
await mc.Api.exec("whitelist remove Alex")

# Управление сервером
await mc.Api.exec("time set day")
await mc.Api.exec("weather clear")
await mc.Api.exec("op Alex")
await mc.Api.exec("kick Steve")

# Данные и табло
await mc.Api.exec("scoreboard objectives add kills deathCount")
```

> **Напоминание о безопасности**: `Api.exec` обладает полными правами консоли сервера (включая stop/deop и т.д.); не открывайте неаутентифицированные точки входа недоверенным вызывающим сторонам.

### Неподдерживаемые стандартные действия

Следующие стандартные действия не имеют соответствующих возможностей RCON; вызовы возвращают `retcode=10002` или `33001` (нет соединения):

- `delete_message` (в Minecraft нет отзыва сообщений)
- `get_friend_list` / `get_group_list` (используйте `get_player_list` вместо них)

### Универсальная точка входа действий

```python
# send_message: эквивалент цепочки Send
result = await mc.call_api(
    "send_message",
    account_id="default",
    target_type="user", target_id="Steve",
    message=[{"type": "text", "data": {"text": "hi"}}],
)
```

## Возвращаемое значение методов отправки

```python
{
    "status": "ok",                  # ok / failed
    "retcode": 0,                    # 0 успех; 33001 нет соединения/сбой выполнения; 10002 не поддерживается
    "data": {"command_output": "..."},  # Эхо команды RCON
    "self": {"platform": "minecraft", "user_id": "mc1"},
    "message_id": "uuid",            # Сгенерированный идентификатор сообщения (у tellraw/say нет реального ID сообщения)
    "message": "",
    "minecraft_raw": {"output": "..."}
}
```

## Типы событий (enable_log_tail = true)

Перед использованием возможностей этой платформы проверяйте `platform == "minecraft"`. **Протокол RCON не может получать события чата** (чистый протокол запрос-ответ); событийная часть опирается на прослушивание лога.

### Сопоставление событий

| Строка лога сервера | Событие адаптера | Описание |
|--------------|--------------|------|
| `[12:34:56] [...]: <Steve> привет` | message (`detail_type: server`) | Чат игрока |
| `[12:35:00] [...]: Alex joined the game` | notice (`detail_type: group_member_increase`, `sub_type: server_joined`) | Вход игрока |
| `[12:36:00] [...]: Alex left the game` | notice (`detail_type: group_member_decrease`, `sub_type: server_left`) | Выход игрока |

### Пример полей события

```python
# Чат
{
  "id": "uuid",
  "time": 1793277000,
  "type": "message",
  "detail_type": "server",
  "platform": "minecraft",
  "self": {"platform": "minecraft", "user_id": "mc1", "user_name": "mc1", "account_id": "default"},
  "user_id": "Steve",                      # Имя игрока
  "message": [{"type": "text", "data": {"text": "Привет, мир"}}],
  "alt_message": "Привет, мир",
  "group_id": "mc1",                       # bot_id
  "minecraft_raw": {"line": "[12:34:56] [Server thread/INFO]: <Steve> Привет, мир"},
  "minecraft_raw_type": "log_line"
}

# Вход (notice)
{
  "type": "notice",
  "detail_type": "group_member_increase",  # Выход — group_member_decrease
  "sub_type": "server_joined",             # Исходный тип сохраняется в sub_type (выход — server_left)
  "user_id": "Alex",
  "operator_id": "Alex",
  "group_id": "mc1",
  "minecraft_raw": {"line": "..."},
  "minecraft_raw_type": "log_line"
}
```

### Дедупликация эха

Эхо команд `say` / `tellraw` также записывается в лог. Адаптер при отправке фиксирует отпечаток содержимого (окно 30 секунд); при появлении идентичного содержимого в логе испускание пропускается, чтобы сообщения самого бота не возвращались как полученные события.

## Примечания

1. **RCON не может получать события чата**: ограничение самого протокола (чистый запрос-ответ); для событийной части обязательно включите прослушивание лога
2. **Доступность пути лога**: адаптер работает на той же машине, что и сервер, либо каталог лога смонтирован (в контейнерных сценариях монтируйте `logs/`)
3. **Формат лога**: опирается на формат по умолчанию vanilla / основных сборок (Paper, Fabric и т.д.); плагины, меняющие формат лога (например, кастомные chat-плагины), могут не разбираться
4. **Ограничение параллелизма RCON**: Minecraft RCON обрабатывает одно соединение последовательно; в адаптер встроены блокировка и keepalive (пустая команда каждые 30 секунд)
5. **Окно дедупликации эха**: идентичное содержимое испускается только один раз в течение 30 секунд
6. **Безопасность**: `Api.exec` обладает правами уровня консоли; не открывайте его недоверенным вызывающим сторонам
