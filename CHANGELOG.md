# 更新日志

所有版本更新遵循 [语义化版本控制](https://semver.org/lang/zh-CN/) 规范。

> **如何阅读本日志**
> 每个版本分为 "新增"/"变更"/"修复"/"移除"/"废弃" 等部分。建议开发者在升级前先阅读对应版本的 Breaking Change 和修复内容。

---

## [0.1.6] - 2026/12/11

### 变更

- 框架改为软依赖：`dependencies` 不再声明 ErisPulse，pip 安装不再拉取框架；最低支持 2.11.1（消息事件依赖 `emit_event`，该 API 自 SDK 2.11.1 提供），以类属性 `min_sdk_version` 声明（低于该版本加载期报错并跳过本适配器），`[tool.erispulse].min_sdk` 与运行时版本警告阈值同步对齐。

## [0.1.5] - 2026/12/11

### 修复

- 异常路径不再静默吞掉：RCON 断线重连、命令超时/中断、关闭清理与日志监听 stat 失败均按级别留痕（可重试 debug/warning 带账户上下文），失败响应行为不变；RCON 认证改按响应 rid=-1 判定密码错误（原先误检请求 rid 导致认证失败不被发现）；重连/保活/超时参数集中为类常量。

## [0.1.4] - 2026/12/11

### 变更

- 声明全局配置类（空 BaseConfig：本适配器无全局配置项，配置键与账户默认值不变）。

## [0.1.3] - 2026/12/09

### 修复

- 全服会话类型 `server` 接入 SDK 自定义会话类型机制：`start()` 注册（接收/发送类型均为 `server`，`id_field=group_id`，platform=`minecraft`），`shutdown()` 注销；入站消息 `detail_type` 取值保持 `server` 不变，既有下游零影响。
- 全服聊天事件（`detail_type=server`）补齐 `group_id` 字段（值为 `bot_id`），与 platform-features.md 既有事件字段示例及 notice 事件一致。