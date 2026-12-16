# mini_code_agent

本地 AI 编程助手命令行工具。通过命令行输入问题，调用大模型（DeepSeek）回答，返回「总结 + 详细内容」结构化结果，终端彩色输出。

> 当前版本：v0.2（工程底座：双子命令、分级日志、异常分层）
> 定位：学习 Python CLI 工程化 + 大模型应用开发的练手项目，适合作为 AI 应用开发方向的作品集。

---

## ✨ 功能特性

- 命令行输入问题，调用 DeepSeek 大模型接口
- 返回结构化结果：**一句话总结 + 详细回答正文**
- 彩色终端输出，可读性好
- 配置与代码分离，API 密钥通过 `.env` 管理，避免泄露
- Pydantic 强制校验大模型返回格式，防止脏数据导致程序崩溃
- `version` / `ask` 双子命令，退出 Typer 单命令模式
- 分级日志落文件，记录模型名、耗时与 token 用量
- 异常按配置 / 网络 / 格式三类分开，文案与退出码各自独立
- 分层架构设计，便于后续扩展（多轮对话、多模型、RAG）

---

## 🛠️ 技术栈

| 技术 | 用途 |
|---|---|
| Python 3.10+ | 主体开发语言 |
| Typer | 命令行框架（命令注册、参数解析） |
| Rich | 终端彩色输出 |
| Pydantic | 数据模型定义与格式校验 |
| python-dotenv | 读取 `.env` 环境变量配置 |
| OpenAI SDK | 调用 DeepSeek 兼容接口 |
| logging（标准库） | 分级日志、按天落文件 |

---

## 📈 版本进度

- [x] v0.1 基础命令行框架 + LLM 调用 + 结构化返回
- [x] v0.2 双子命令 + 分级日志 + 异常分层
- [ ] v0.3 Agent 骨架（LangGraph + Function Calling）
- [ ] v0.4 会话记忆（多轮对话、重启不丢）
- [ ] v0.5 多模型抽象
- [ ] v0.6 文本 RAG
- [ ] v0.7 代码 RAG（tree-sitter 语义分块）
- [ ] v0.8 多工具 + Trace
- [ ] v0.9 测试与 CI
- [ ] v1.0 打包分发

---

## 📁 项目结构

```
mini_code_agent/
├── src/code_agent/          # 源码包
│   ├── __init__.py          # 包标记 + __version__
│   ├── __main__.py          # 包启动入口
│   ├── cli.py               # 交互层：命令注册、输出、退出码
│   ├── llm.py               # 业务层：模型调用、异常分类、剥围栏
│   ├── log.py               # 日志工厂：按天落文件
│   └── schemas.py           # 数据层：Pydantic 模型
├── dev-log/                 # 版本开发日志
│   ├── v0.1.md
│   └── v0.2.md
├── docs/                    # 项目文档
│   ├── architecture.md      # 架构设计
│   ├── faq.md               # 排错手册
│   ├── PROJECT_CONTEXT.md   # AI 交接书
│   ├── STATE.md             # 当前状态
│   └── screenshots/         # 运行截图
├── notes/                   # 学习笔记
├── logs/                    # 运行日志（gitignore）
├── .env / .env.example / .gitignore
├── CHANGELOG.md / README.md / requirements.txt
```

---

## 🚀 环境部署

### 1. 创建虚拟环境

```bash
# 在项目根目录执行
python -m venv venv

# Windows PowerShell 激活
.\venv\Scripts\Activate.ps1

# Linux / macOS 激活
source venv/bin/activate
```

> PowerShell 提示「禁止运行脚本」时，先执行 `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` 再激活。

激活成功后，命令提示符前会出现 `(venv)`。

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

> 依赖有新增时，用 `pip freeze > requirements.txt` 重新导出依赖清单，保持清单和实际安装一致。

### 3. 配置密钥

复制模板生成 `.env`：

```bash
cp .env.example .env
```

编辑 `.env`，填入你的 API 密钥：

```text
LLM_API_KEY=sk-你的密钥
LLM_BASE_URL=[https://api.deepseek.com/v1](https://api.deepseek.com/v1)
LLM_MODEL=deepseek-chat
```

> ⚠️ `.env` 已加入 `.gitignore`，不会提交，密钥切勿泄露。

### 4. 运行

```bash
# 查看版本
python -m src.code_agent version

# 提问
python -m src.code_agent ask "解释 Pydantic 的作用"
```

> 必须在项目根目录、且已激活 venv；`ask` 不可省略，否则报 `No such command`。

日志写在 `logs/app-YYYYMMDD.log`，查看（Windows PowerShell）：

```powershell
Get-ChildItem logs\app-*.log | Get-Content -Encoding UTF8 -Tail 20
```

退出码：`0` 成功 / `1` 未知错误 / `2` 命令用法错误 / `3` 配置 / `4` 网络 / `5` 格式。

---

## 📸 运行截图

![运行截图](docs/screenshots/v0.1.png)

> 图为 v0.1 首次跑通的输出；v0.2 的双命令与日志效果见 `dev-log/v0.2.md`。

---

## ⚠️ 已知限制（v0.2）

- 无多轮对话能力，每次提问均为独立会话（v0.4）
- 日志级别写死在代码里，未做 `LOG_LEVEL` 配置化
- 日志按天分文件但不会自动清理
- 无单元测试与 CI（v0.9）

---

## 📌 后续计划

- v0.3：Agent 骨架（LangGraph + Function Calling）
- v0.4：会话记忆
- v0.5：多模型抽象
- v0.6 / v0.7：文本 RAG / 代码 RAG
- v0.8 ~ v1.0：多工具 + Trace、测试与 CI、打包交付

详见 [CHANGELOG.md](CHANGELOG.md) 与 `dev-log/`。

---

## 📚 相关文档

- [架构设计](docs/architecture.md)
- [常见问题 FAQ](docs/faq.md)
- [开发日志 v0.1](dev-log/v0.1.md)
- [开发日志 v0.2](dev-log/v0.2.md)
- [学习笔记](notes/)

---

## 🔒 安全提示

- API 密钥只存在 `.env`，绝不提交到 Git。
- 不要将密钥发送给他人，密钥泄露请立即在平台删除并重新创建。

---

## 📄 协议

本项目为个人学习用途，遵循 MIT 协议（待补充）。

---