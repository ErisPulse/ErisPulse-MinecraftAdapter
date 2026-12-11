"""配置声明形态契约（离线）：基类归属、默认值、键集合。

不读取用户 config、不发起 RCON 连接；仅断言类声明与 dataclass 默认值。
"""

from dataclasses import fields, is_dataclass

from ErisPulse.Core.Bases import BaseConfig, BotAccountConfig

from MinecraftAdapter.Core import MinecraftAdapter

# 已发布账户配置键（含 BotAccountConfig 基础字段），不得改名
ACCOUNT_KEYS = {
    "enabled",
    "name",
    "host",
    "port",
    "password",
    "bot_id",
    "enable_log_tail",
    "log_path",
    "poll_interval",
}


def test_global_config_declared_as_empty_baseconfig():
    cls = MinecraftAdapter.ConfigClass
    assert cls is not None
    assert is_dataclass(cls)
    assert issubclass(cls, BaseConfig)
    assert cls.__doc__, "空全局配置类需在 docstring 说明无全局配置项"
    assert {f.name for f in fields(cls)} == set()


def test_account_config_is_botaccountconfig_subclass():
    cls = MinecraftAdapter.AccountConfigClass
    assert cls is not None
    assert is_dataclass(cls)
    assert issubclass(cls, BotAccountConfig)


def test_account_defaults_unchanged():
    cfg = MinecraftAdapter.AccountConfigClass()
    assert cfg.enabled is True
    assert cfg.name == ""
    assert cfg.host == "127.0.0.1"
    assert cfg.port == 25575
    assert cfg.password == ""
    assert cfg.bot_id == ""
    assert cfg.enable_log_tail is False
    assert cfg.log_path == "logs/latest.log"
    assert cfg.poll_interval == 1.0


def test_account_key_set_unchanged():
    names = {f.name for f in fields(MinecraftAdapter.AccountConfigClass)}
    assert names == ACCOUNT_KEYS
    assert not any(n.startswith("_") for n in names)
