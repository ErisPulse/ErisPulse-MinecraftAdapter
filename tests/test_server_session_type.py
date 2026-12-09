"""全服会话类型 server：SDK 自定义会话类型注册/注销与事件目标字段

桩化 SDK 与账户配置：不发起 RCON 连接、不读取用户配置。
"""

import asyncio
from types import SimpleNamespace

import pytest

from ErisPulse.Core import logger as global_logger
from ErisPulse.Core.Event import session_type as st

from MinecraftAdapter.Core import MinecraftAdapter

CHAT_LINE = "[12:34:56] [Server thread/INFO]: <Steve> hello"
JOIN_LINE = "[12:35:00] [Server thread/INFO]: Alex joined the game"


@pytest.fixture
def adapter(monkeypatch):
    # 账户配置置空：start() 不创建 RCON 连接任务
    monkeypatch.setattr(MinecraftAdapter, "accounts", property(lambda self: {}))
    sdk_stub = SimpleNamespace(
        logger=SimpleNamespace(get_child=lambda name, relative=False: global_logger),
    )
    ad = MinecraftAdapter(sdk_ref=sdk_stub)
    yield ad
    st.unregister_custom_type("server", platform="minecraft")


def _server_event() -> dict:
    return {
        "type": "message",
        "detail_type": "server",
        "platform": "minecraft",
        "user_id": "Steve",
        "group_id": "mc1",
    }


def test_start_registers_server_session_type(adapter):
    asyncio.run(adapter.start())
    event = _server_event()
    assert st.infer_receive_type(event, platform="minecraft") == "server"
    assert st.get_id_field("server", platform="minecraft") == "group_id"
    assert st.convert_to_send_type("server", platform="minecraft") == "server"
    assert st.get_send_type_and_target_id(event, platform="minecraft") == ("server", "mc1")


def test_shutdown_unregisters_server_session_type(adapter):
    asyncio.run(adapter.start())
    asyncio.run(adapter.shutdown())
    # 注销后回退标准映射：server 不再是已注册会话类型
    assert st.get_id_field("server", platform="minecraft") == "user_id"
    assert st.infer_receive_type(_server_event(), platform="minecraft") == "group"


def test_start_shutdown_idempotent(adapter):
    asyncio.run(adapter.start())
    asyncio.run(adapter.start())
    assert st.infer_receive_type(_server_event(), platform="minecraft") == "server"
    asyncio.run(adapter.shutdown())
    asyncio.run(adapter.shutdown())
    assert st.get_id_field("server", platform="minecraft") == "user_id"


def _emit_one(adapter, monkeypatch, line: str) -> dict:
    emitted = []

    async def fake_emit(ev):
        emitted.append(ev)

    monkeypatch.setattr(adapter, "emit_event", fake_emit)
    rt = SimpleNamespace(bot_id="mc1", name="mc1", is_echo=lambda key: False)

    async def run():
        adapter._process_log_line(rt, line)
        await asyncio.sleep(0)

    asyncio.run(run())
    assert len(emitted) == 1
    return emitted[0]


def test_server_chat_event_carries_group_id(adapter, monkeypatch):
    ev = _emit_one(adapter, monkeypatch, CHAT_LINE)
    assert ev["type"] == "message"
    assert ev["detail_type"] == "server"
    assert ev["user_id"] == "Steve"
    # 会话目标字段：group_id = bot_id（platform-features.md 既有字段契约）
    assert ev["group_id"] == "mc1"


def test_notice_event_group_id_unchanged(adapter, monkeypatch):
    ev = _emit_one(adapter, monkeypatch, JOIN_LINE)
    assert ev["type"] == "notice"
    assert ev["detail_type"] == "group_member_increase"
    assert ev["sub_type"] == "server_joined"
    assert ev["group_id"] == "mc1"