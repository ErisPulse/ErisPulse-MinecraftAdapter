"""框架软依赖契约（离线）：发行元数据不声明 ErisPulse，最低版本由 [tool.erispulse].min_sdk 声明。

- pyproject 的 dependencies 不含 ErisPulse 硬依赖
- min_sdk 与运行时检测常量一致
- 以 importlib 桩替代 ErisPulse 运行时接口后，包在子进程中可导入

不读取用户 config、不发起网络请求、不连接 RCON。
"""

import subprocess
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # Python < 3.11
    import tomli as tomllib

REPO_ROOT = Path(__file__).resolve().parent.parent

STUB_SCRIPT = r"""
import sys
import types


def _mod(name):
    module = types.ModuleType(name)
    sys.modules[name] = module
    return module


class _Logger:
    def get_child(self, *args, **kwargs):
        return self

    def __getattr__(self, name):
        return lambda *args, **kwargs: None


class BaseConfig:
    pass


class BotAccountConfig:
    pass


class _BaseSend:
    pass


class _BaseApi:
    pass


class BaseAdapter:
    Send = _BaseSend
    Api = _BaseApi


ep = _mod("ErisPulse")
ep.sdk = types.SimpleNamespace(__version__="0.0.0-stub")

core = _mod("ErisPulse.Core")
core.logger = _Logger()

bases = _mod("ErisPulse.Core.Bases")
bases.BaseConfig = BaseConfig
bases.BotAccountConfig = BotAccountConfig
bases.BaseAdapter = BaseAdapter
core.Bases = bases

event = _mod("ErisPulse.Core.Event")
session_type = _mod("ErisPulse.Core.Event.session_type")
session_type.register_custom_type = lambda *args, **kwargs: True
session_type.unregister_custom_type = lambda *args, **kwargs: True
event.session_type = session_type
core.Event = event

runtime = _mod("ErisPulse.runtime")
tasks = _mod("ErisPulse.runtime.tasks")
tasks.spawn_background = lambda coro: None
runtime.tasks = tasks

stub_ep = sys.modules["ErisPulse"]
from MinecraftAdapter import MinecraftAdapter, __version__

assert sys.modules["ErisPulse"] is stub_ep
assert MinecraftAdapter is not None
assert __version__
print("import-ok")
"""


def _pyproject():
    with (REPO_ROOT / "pyproject.toml").open("rb") as handle:
        return tomllib.load(handle)


def test_no_hard_framework_dependency():
    deps = _pyproject()["project"].get("dependencies", [])
    assert not any(str(dep).lower().startswith("erispulse") for dep in deps)


def test_min_sdk_declared_and_matches_runtime_guard():
    data = _pyproject()
    min_sdk = data["tool"]["erispulse"]["min_sdk"]
    parts = min_sdk.split(".")
    assert len(parts) == 3 and all(part.isdigit() for part in parts)
    sys.path.insert(0, str(REPO_ROOT))
    try:
        from MinecraftAdapter.Core import MIN_FRAMEWORK_VERSION
    finally:
        sys.path.pop(0)
    assert tuple(int(part) for part in parts) == tuple(MIN_FRAMEWORK_VERSION)


def test_package_imports_with_stubbed_framework():
    proc = subprocess.run(
        [sys.executable, "-c", STUB_SCRIPT],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    assert "import-ok" in proc.stdout
