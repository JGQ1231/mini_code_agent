# Changelog
本项目遵循 [语义化版本](https://semver.org/lang/zh-CN/)，格式参考 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.0.0/)。

## v0.2 (2026-12-16)

### 新增
- `version` 子命令，退出 Typer 单命令模式；`ask` 恢复为标准子命令
- 分级日志：标准库 logging，按天落文件 `logs/app-YYYYMMDD.log`，记录模型名 / 耗时 / token 用量
- 异常三分：配置 / 网络 / 格式，各自独立异常类型、提示文案与退出码（3 / 4 / 5）
- `strip_json_fence`：解析前剥掉模型返回的 markdown 代码围栏，剥过记一条 warning

### 变更
- `LLMClient` 改为按命令惰性创建，`import` 期不再依赖密钥，无 `.env` 也能跑 `--help` / `version`
- 版本号单一来源：`__init__.py` 的 `__version__`
- 错误提示改走 stderr（`Console(stderr=True)`），正常输出与错误分离
- 日志只落文件，控制台继续由 Rich 独占

### 修复
- `system_prompt` 开头多出的一个引号
- Rich 15 下 `Console.print(..., err=True)` 抛 `TypeError`，错误提示路径不可用
- `.gitignore` 补充 `logs/`

### 已知问题
- 日志级别写死为 DEBUG，未做环境变量配置化
- 日志无清理策略，按天分文件但不会自动删除
- 无单元测试与 CI（规划在 v0.9）

## v0.1 (2026-10-29)

### 新增
- 搭建命令行入口，支持通过 `python -m src.code_agent "问题"` 发起提问
- 接入兼容 OpenAI 协议的 LLM 接口（DeepSeek），密钥通过 `.env` 管理，与代码分离
- 使用 Pydantic v2 对返回结果做 JSON 结构化校验，返回 `summary` + `content` 两个字段
- 使用 Rich 实现终端彩色输出，结果可读性更好
- 建立分层包结构 `schemas / llm / cli`，后续扩展不用动整体架构

### 已知问题
- Typer 处于单命令模式，`ask` 不能作为子命令使用，调用时需去掉 `ask` 直接传参（技术细节见 [dev-log/v0.1.md](dev-log/v0.1.md)）
- 无多轮对话能力，每次提问均为独立会话
- 无日志系统，异常统一以通用错误提示展示

### 后续计划
- 路线图以 `docs/PROJECT_CONTEXT.md` 6.2 为唯一口径，本文件只记已发生的事

---

### 版本总览
| 版本 | 主题 | 状态 |
|---|---|---|
| v0.1 | 基础 CLI 闭环：LLM 调用 + 结构化返回 | ✅ 已完成 |
| v0.2 | 工程底座：双子命令 + 分级日志 + 异常分层 | ✅ 已完成 |
| v0.3 | Agent 骨架：LangGraph + Function Calling | 待开发 |
| v0.4 | 会话记忆：JSON/SQLite 持久化 | 待开发 |
| v0.5 | 多模型：ABC/Protocol 抽象 | 待开发 |
| v0.6 | 文本 RAG：Chroma + Embedding | 待开发 |
| v0.7 | 代码 RAG：tree-sitter 语义分块 | 待开发 |
| v0.8 | 多工具 + 自建 Trace | 待开发 |
| v0.9 | 质量：pytest + CI | 待开发 |
| v1.0 | 交付：打包 + 文档 | 待开发 |

---

> 使用说明：每个版本封版时，在文件最上方新增 `## vX.Y (YYYY-MM-DD)` 条目，无内容的小节直接省略。