"""异常路径契约：RCON 断线重连留痕、命令超时失败响应、坏认证响应抛错、关闭清理失败留痕不崩溃。"""

import asyncio
import logging
import types

import MinecraftAdapter.Core as core
import pytest
from MinecraftAdapter.Core import (
    MinecraftAdapter,
    RconClient,
    RconError,
    _AccountRuntime,
)


def make_adapter():
    adapter = MinecraftAdapter.__new__(MinecraftAdapter)
    adapter.logger = logging.getLogger("minecraft-exc-test")
    adapter._platform = "minecraft"
    adapter._runtimes = {}
    adapter._tasks = {}

    async def emit_meta(*args, **kwargs):
        return None

    adapter.emit_meta = emit_meta
    return adapter


def make_rt():
    config = types.SimpleNamespace(
        host="stub", port=25575, password="p", bot_id="mc1",
        enable_log_tail=False, log_path="", poll_interval=1.0,
    )
    return _AccountRuntime("srv", config)


class FakeRcon:
    def __init__(self, connect_behavior=None):
        self.connect_behavior = connect_behavior
        self.close_calls = 0
        self.connected = False

    async def connect(self):
        if self.connect_behavior:
            return await self.connect_behavior(self)
        self.connected = True

    async def close(self):
        self.close_calls += 1


def patch_sleep_stop(monkeypatch, delays, stop_after):
    """sleep 记录退避；达次数后抛 CancelledError 终止 while True 重连循环。"""
    async def fake_sleep(delay):
        delays.append(delay)
        if len(delays) >= stop_after:
            raise asyncio.CancelledError()

    monkeypatch.setattr(core.asyncio, "sleep", fake_sleep)
    return delays


@pytest.mark.asyncio
async def test_rcon_disconnect_retries_with_backoff(monkeypatch, caplog):
    """断线：connect 拒绝 → warning 留痕（含账户），指数退避重试不崩溃。"""
    adapter = make_adapter()
    rt = make_rt()

    async def refuse(self):
        raise ConnectionError("stub refuse")

    monkeypatch.setattr(core, "RconClient", lambda *a: FakeRcon(connect_behavior=refuse))
    delays = patch_sleep_stop(monkeypatch, [], stop_after=3)

    with caplog.at_level(logging.DEBUG), pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(adapter._run_account(rt), timeout=5)

    assert len(delays) == 3
    assert delays[0] == adapter.RCON_RECONNECT_BASE_DELAY
    assert delays[1] == adapter.RCON_RECONNECT_BASE_DELAY * 2
    assert delays[2] == adapter.RCON_RECONNECT_BASE_DELAY * 4
    assert any(
        r.levelno == logging.WARNING and "RCON 连接失败" in r.message and "srv" in r.message
        for r in caplog.records
    )


@pytest.mark.asyncio
async def test_disconnect_meta_failure_logged_and_cleanup_continues(monkeypatch, caplog):
    """断线清理：disconnect 元事件失败 → debug 留痕，旧连接仍被关闭。"""
    adapter = make_adapter()
    rt = make_rt()
    fake = FakeRcon()
    monkeypatch.setattr(core, "RconClient", lambda *a: fake)

    async def bad_emit(*args, **kwargs):
        raise RuntimeError("stub emit fail")

    adapter.emit_meta = bad_emit

    async def drop_keepalive(rt):
        raise ConnectionError("stub keepalive drop")

    adapter._rcon_keepalive = drop_keepalive
    patch_sleep_stop(monkeypatch, [], stop_after=1)

    with caplog.at_level(logging.DEBUG), pytest.raises(asyncio.CancelledError):
        await asyncio.wait_for(adapter._run_account(rt), timeout=5)

    assert fake.close_calls == 1
    assert any(
        r.levelno == logging.DEBUG and "disconnect 元事件失败" in r.message for r in caplog.records
    )


@pytest.mark.asyncio
async def test_exec_timeout_raises_rcon_error_and_clears_streams(monkeypatch):
    """超时：命令响应挂起 → RconError（含原因），读写流置空交由重连恢复。"""
    rcon = RconClient("stub", 25575, "p")
    rcon._writer = types.SimpleNamespace(is_closing=lambda: False)
    rcon._reader = object()

    async def noop_send(rid, ptype, body):
        return None

    async def hang_recv():
        await asyncio.Event().wait()

    monkeypatch.setattr(rcon, "_send_packet", noop_send)
    monkeypatch.setattr(rcon, "_recv_packet", hang_recv)

    with pytest.raises(RconError):
        await asyncio.wait_for(rcon.exec("list", timeout=0.05), timeout=5)

    assert rcon._writer is None and rcon._reader is None


@pytest.mark.asyncio
async def test_call_api_rcon_failure_returns_error_response(monkeypatch):
    """失败响应：exec 抛 RconError → call_api 返回 33001 失败响应不抛出。"""
    adapter = make_adapter()
    rt = make_rt()

    class BrokenRcon:
        connected = True

        async def exec(self, command, timeout=30.0):
            raise RconError("RCON 命令执行失败: stub drop")

    rt.rcon = BrokenRcon()
    adapter._runtimes["srv"] = rt

    resp = await adapter.call_api(
        "send_message", _account_id="srv", target_type="server",
        message=[{"type": "text", "data": {"text": "hi"}}],
    )
    assert resp["status"] == "failed"
    assert resp["retcode"] == 33001


@pytest.mark.asyncio
async def test_bad_auth_response_raises_rcon_error(monkeypatch):
    """坏响应：认证响应类型异常/rid=-1 → RconError，不建立连接。"""
    rcon = RconClient("stub", 25575, "p")

    async def fake_open(host, port):
        return object(), types.SimpleNamespace(is_closing=lambda: False)

    monkeypatch.setattr(core.asyncio, "open_connection", fake_open)

    async def noop_send(rid, ptype, body):
        return None

    monkeypatch.setattr(rcon, "_send_packet", noop_send)

    async def bad_type_recv():
        return 1, 999, ""

    monkeypatch.setattr(rcon, "_recv_packet", bad_type_recv)
    with pytest.raises(RconError, match="认证响应异常"):
        await rcon.connect()

    async def auth_fail_recv():
        return -1, core.SERVERDATA_AUTH_RESPONSE, ""

    monkeypatch.setattr(rcon, "_recv_packet", auth_fail_recv)
    with pytest.raises(RconError, match="认证失败"):
        await rcon.connect()


@pytest.mark.asyncio
async def test_rcon_close_failure_logged_not_raised(monkeypatch, caplog):
    """关闭清理：wait_closed 失败 → debug 留痕，读写流仍置空。"""
    monkeypatch.setattr(core, "_logger", logging.getLogger("minecraft-rcon-exc-test"))
    rcon = RconClient("stub", 25575, "p")

    class BadWriter:
        def close(self):
            return None

        async def wait_closed(self):
            raise OSError("stub reset")

        def is_closing(self):
            return False

    rcon._writer = BadWriter()
    rcon._reader = object()

    with caplog.at_level(logging.DEBUG):
        await rcon.close()

    assert rcon._writer is None and rcon._reader is None
    assert any(r.levelno == logging.DEBUG and "RCON 关闭连接失败" in r.message for r in caplog.records)