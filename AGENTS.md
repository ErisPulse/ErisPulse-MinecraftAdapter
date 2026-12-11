# ErisPulse-MinecraftAdapter 适配器开发事项

你必须遵守以下规则：

## 协议与兼容
- 1. 事件/动作/消息段遵循 OneBot12 基线；ErisPulse 共享扩展与平台扩展分层标注，规范见 SDK `docs/zh-CN/standards/`（standardization-guide / event-conversion / api-action-spec）
- 2. 入口点 `erispulse.adapter`：`minecraft = MinecraftAdapter:MinecraftAdapter`；服务器会话经 register_custom_type 注册 "server" 目标类型，消息事件 group_id 语义保持兼容
- 3. 平台扩展字段随适配器版本发布定义（名称、类型、语义、必填条件、不支持行为），不得让消费者读源码猜测
- 4. 兼容优先：旧方法签名、旧账户参数（account_id/_account_id 双兼容）、失败响应透传不得破坏；detail_type/group_id 等既有字段语义变更须走配置开关+迁移说明
- 5. 框架为软依赖：`dependencies` 不声明 ErisPulse 硬依赖，运行时版本检测；最低支持版本在 `[tool.erispulse].min_sdk` 声明（当前 2.7.1），新代码尽量兼容旧 ErisPulse（用到新 API 时注明最低版本，注意 emit_event 等旧框架缺失 API 的兼容分支）

## 代码与测试
- 6. 公共方法完整 docstring（:param/:return/:raises）与类型标注；注释只写客观事实，不写设计缘由与历史叙事
- 7. 修 bug 先有红测试；测试离线运行，禁止真实网络请求与读取用户 config；异常路径与正常路径同等对待
- 8. 行为参数（超时/重试/冷却）集中定义，不散落硬编码

## 文档与发布
- 9. 用户可感知变更更新 CHANGELOG.md 当前条目（净差异，不记过程）；platform-features.md 与实现同步
- 10. 版本号三处一致：pyproject.toml、包内 __version__、CHANGELOG；发布走 GitHub Release 触发 python-publish.yml（PyPI trusted publishing）

## 提交信息
- 11. 一行主题：Conventional Commits 类型前缀 + 中文概述；禁括号副标题、禁过程状态注记；细节归 CHANGELOG；不读改自动生成文档