# mini_code_agent 项目上下文交接书 v2.0

> 一句话定位：面向本地代码库的 CLI AI 研发 Agent（对外名 Mini Agent Harness），一个用「干中学」方式逐步长出来的作品集项目。
> 本文用途：任何 AI（Trae / 问答 agent / 学习导师）读完本文即可接管上下文，直接回答项目细节，不需要你再复述背景。

## 0. 这份文档怎么用

| 场景 | 怎么用 |
|---|---|
| 快速问答（问个小问题） | 只粘第 1 节「TL;DR 速览」 |
| 正常开发对话 | 粘第 1～7 节 + 第 10 节「AI 协作准则」 |
| 深度问题（架构、重构、验收） | 全文粘贴，或直接让 agent 读 `docs/PROJECT_CONTEXT.md` |
| 版本封版后 | 只需更新本文件第 3、6、12 节，其余不动 |

**维护规则**：本文件是项目唯一事实源（Single Source of Truth）。代码与本文冲突时，以代码为准，并立刻回来修本文。

---

## 1. TL;DR 速览（约 20 行，可单独粘贴）

```text
项目：mini_code_agent —— 本地 CLI AI 编程助手，逐版本演进为面向代码库的研发 Agent。
身份：计算机专业大三学生，目标 AI 应用开发 / AI Agent 方向实习（寒假投递，主投字节 App Infra、华为鲲鹏）。
理念：项目驱动、干中学。70% 时间写项目，30% 学当前卡住的技术点；一个版本最多引入 2 个新技术点。
当前：v0.2 代码完成，待重写验收后打 tag v0.2，仓库 https://github.com/JGQ1231/mini_code_agent
技术栈（已用）：Python 3.10+ / Typer / Rich / Pydantic v2 / python-dotenv / openai SDK（接 DeepSeek）
架构：三层单向依赖 —— schemas.py（数据层）← llm.py（业务层）← cli.py（交互层）
入口：python -m src.code_agent ask "问题"（另有 version 子命令；必须在项目根目录、必须激活 venv）
规范：Conventional Commits（feat/fix/docs/refactor/test/chore）；每版打 tag；每版补 dev-log + CHANGELOG + README
回答我的问题时：不要重复确认已知信息；不要一次性甩全量代码；先给思路和取舍，再给最小可运行片段。
```

---

## 2. 项目是什么

### 2.1 一句话

在终端输入一个编程问题，程序调用大模型（当前 DeepSeek），返回「一句话总结 + 详细回答正文」的结构化结果，彩色输出。

### 2.2 它同时承担三个角色

| 角色 | 具体要求 |
|---|---|
| 学习载体 | 每引入一个技术点，必须真正用进当前版本，不做脱离项目的 demo |
| 作品集 | 仓库要能让面试官 3 分钟内看懂：能跑、有层次、有迭代痕迹 |
| 面试素材 | 每个版本都要能讲出「为什么这么选 / 踩了什么坑 / 怎么验证的」 |

### 2.3 求职锚点

- 方向：AI 应用开发（Agent 工程），**不是**算法岗、**不是**模型训练岗
- 主投：字节 App Infra AI Agent（移动研发 Agent Harness）
- 备投：华为鲲鹏开源实习、各类 LLM 应用 / RAG / AI Agent 实习
- 简历关键词：CLI Agent、Function Calling、LangGraph、RAG、tree-sitter 代码语义分块、Trace、自动化评估

### 2.4 明确不做（本学期）

模型训练与微调、深度学习理论、C++/Rust 底层、完整编译原理、分布式向量库、大规模集群部署。

### 2.5 差异点（为什么这个项目值得写进简历）

普通 RAG 项目是按字符/按行切文档；本项目在 v0.6 会用 tree-sitter 按 AST 的**函数/类节点**切代码，实现代码语义分块。这是「代码 Agent」区别于「文档问答」的关键，也是最容易被追问的点。

---

## 3. 当前真实状态（v0.2 代码完成，待打 tag）

### 3.1 版本信息

| 项 | 值 |
|---|---|
| 版本 | v0.2 |
| tag | 待打（`/rewrite chat()` 验收通过后） |
| 提交数 | v0.2 期间 10 次代码提交（feat / fix / refactor）+ 1 次文档收口 |
| 仓库 | https://github.com/JGQ1231/mini_code_agent |
| 分支 | `master`（单分支直提；GitHub 默认已改为 `main`，本地仍是 `master`，暂不统一） |
| 已知缺陷 | 无，3.6 四条已全部清零 |

### 3.2 代码清单（全部 6 个 py 文件）

| 文件 | 层 | 职责 |
|---|---|---|
| `src/code_agent/__init__.py` | — | 包标记 + `__version__ = "0.2.0"`，版本号唯一来源 |
| `src/code_agent/__main__.py` | 入口 | `from .cli import app`，使 `python -m src.code_agent` 可启动 |
| `src/code_agent/schemas.py` | 数据层 | Pydantic 模型 `BaseAnswer`（`summary` / `content`） |
| `src/code_agent/llm.py` | 业务层 | `LLMClient`；三类异常、剥围栏、耗时与 token 日志 |
| `src/code_agent/log.py` | 横切 | `create_logger()` 工厂，按天落文件 |
| `src/code_agent/cli.py` | 交互层 | `version` / `ask` 双子命令、Rich 输出、`err_console`、退出码 |

### 3.3 关键实现细节（不是概括，是现状）

```python
# schemas.py
class BaseAnswer(BaseModel):
    summary: str = Field(description="一句话总结回答核心内容")
    content: str = Field(description="详细的回答正文，分点说明时用换行分隔")
```

```python
# llm.py 骨架
load_dotenv()                                    # import 时读取 .env

class ConfigError(Exception): ...                # 配置问题 -> 退出码 3
class NetworkError(Exception): ...               # 网络/服务端问题 -> 退出码 4
class FormatError(Exception): ...                # 返回结构不对 -> 退出码 5

def strip_json_fence(raw: str) -> tuple[str, bool]:
    # 剥掉 ```json 围栏，返回（可解析文本, 是否剥过）
    ...

class LLMClient:
    def __init__(self):
        api_key = os.getenv("LLM_API_KEY")
        if not api_key:                          # 自己判空，不依赖 SDK 的报错文案
            raise ConfigError("没有找到 LLM_API_KEY，请检查项目根目录的 .env")
        self.client = OpenAI(api_key=api_key, base_url=os.getenv("LLM_BASE_URL"))
        self.model = os.getenv("LLM_MODEL", "deepseek-chat")

    def chat(self, user_question: str) -> BaseAnswer:
        logger = create_logger(__name__)         # 每次进来取一次，工厂内判重
        logger.debug("准备请求：模型=%s 问题长度=%d", self.model, len(user_question))

        started_at = time.perf_counter()         # 单调高精度计时器
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": system_prompt},
                          {"role": "user", "content": user_question}],
                temperature=0.1,                 # 压低随机性
                response_format={"type": "json_object"}   # 强制 JSON 模式
            )
            cleaned, stripped = strip_json_fence(response.choices[0].message.content)
            if stripped:
                logger.warning("模型返回带了 markdown 围栏，已自动剥掉")
            result = BaseAnswer.model_validate_json(cleaned)
            # 记 info：模型名 / 耗时 / token；usage 为 None 时记 0
            logger.info("模型=%s 耗时=%.2f秒 prompt_tokens=%d completion_tokens=%d", ...)
            return result
        except ValidationError as e:
            raise FormatError("模型返回不是约定的 JSON 结构") from e
        except (AuthenticationError, PermissionDeniedError) as e:
            raise ConfigError("API Key 无效或没有权限 ...") from e
        except APITimeoutError as e:             # 必须写在 APIConnectionError 之前
            raise NetworkError("请求超时，请稍后重试") from e
        except APIConnectionError as e:
            raise NetworkError("无法连接到服务，请检查网络或代理") from e
        except APIStatusError as e:
            raise NetworkError("服务暂时不可用，请稍后重试") from e
        except Exception as e:
            raise RuntimeError(f"调用大模型失败: {e}") from e
```

```python
# log.py 骨架
def create_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:                  # 同名 Logger 全局唯一，不判重会重复挂 handler
        return logger
    os.makedirs("logs", exist_ok=True)
    handler = logging.FileHandler(_today_log_file(), encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)       # 阈值：只落文件，控制台不接
    logger.propagate = False             # 不让日志再往 root 传
    return logger
```

```python
# cli.py 骨架
app = typer.Typer(help="Mini Code Agent - 本地代码智能助手")
console = Console()
err_console = Console(stderr=True)       # 错误走 stderr（Rich 15 已无 err 参数）

@app.command()
def ask(question: str = typer.Argument(..., help="要提问的问题")):
    try:
        llm_client = LLMClient()         # 放进 try：缺密钥时抛 ConfigError 才能被接住
        answer = llm_client.chat(question)
        # Rich 打印 summary / content
    except ConfigError as e:  err_console.print(...); raise typer.Exit(code=3)
    except NetworkError as e: err_console.print(...); raise typer.Exit(code=4)
    except FormatError as e:  err_console.print(...); raise typer.Exit(code=5)
    except RuntimeError as e: err_console.print(...); raise typer.Exit(code=1)

@app.command()
def version() -> None:
    console.print(__version__)           # 版本号只从 __init__.py 读
```

### 3.4 运行方式

```powershell
# 必须在项目根目录，且已激活 venv
python -m venv venv
.\venv\Scripts\Activate.ps1    # Windows PowerShell
pip install -r requirements.txt
Copy-Item .env.example .env    # 然后填入真实 LLM_API_KEY
python -m src.code_agent version
python -m src.code_agent ask "解释 Pydantic 的作用"
```

配置项：`LLM_API_KEY` / `LLM_BASE_URL`（默认 `https://api.deepseek.com/v1`）/ `LLM_MODEL`（默认 `deepseek-chat`）。

退出码：`0` 成功 / `1` 未知错误 / `2` 命令用法错误（框架占用）/ `3` 配置 / `4` 网络 / `5` 格式。日志在 `logs/app-YYYYMMDD.log`。

### 3.5 已验证 / 未验证

| 项 | 状态 |
|---|---|
| 命令行能发起提问并拿到结构化结果 | ✅ 已验证 |
| `version` 输出 `0.2.0`；`ask` 正常；不带 `ask` 报用法错误 | ✅ 已验证 |
| Pydantic 能拦住格式异常并转成友好报错 | ✅ 已验证（v0.2 修掉 Rich bug 后才真正跑通） |
| 配置 / 网络 / 格式三类文案与退出码 3 / 4 / 5 | ✅ 已验证 |
| 日志按天落文件，含模型名 / 耗时 / token | ✅ 已验证 |
| 密钥不进 Git（`.env` 在 `.gitignore`） | ✅ 已验证 |
| 单元测试 | ❌ 不存在（留给 v0.9） |
| CI | ❌ 不存在 |
| 运行截图 | ✅ `docs/screenshots/v0.1.png` |

### 3.6 已修复缺陷（v0.2 留档）

这些是 v0.1 读代码发现的真实问题，v0.2 已全部处理，留档便于回看：

1. ✅ **`system_prompt=""""` 四引号**：改为三引号，prompt 首字符不再混入 `"`。
2. ✅ **`llm_client = LLMClient()` 模块级实例化**：移进 `ask()` 的 `try`，`import` 期不再构造 client；无 `.env` 机器上 `--help` / `version` 可用。
3. ✅ **`tests/__init__.py` 命名**：本来就叫对了，当时只是目录未提交，现已提交，不构成缺陷。
4. ✅ **异常统一包成 `RuntimeError`**：拆成 `ConfigError` / `NetworkError` / `FormatError`，退出码 3 / 4 / 5，`RuntimeError` 只兜未知错误。
5. ✅ **没有围栏兜底解析**：新增纯函数 `strip_json_fence`，解析前先剥围栏，剥过记 warning；剥不动照旧抛 `FormatError`。

---

## 4. 架构

### 4.1 三层单向依赖

```text
        ┌─────────────────────────────┐
        │  cli.py  交互层              │  负责：命令注册、参数、输出、退出码
        └──────────────┬──────────────┘
                       │ 依赖（单向，不回头）
        ┌──────────────▼──────────────┐
        │  llm.py  业务层              │  负责：调模型、配置读取、异常统一
        └──────────────┬──────────────┘
                       │ 依赖
        ┌──────────────▼──────────────┐
        │  schemas.py  数据层          │  负责：数据结构与校验契约
        └─────────────────────────────┘
```

### 4.2 数据流

```text
用户输入 question
  → cli.ask() 组装请求
  → llm.LLMClient.chat() 调 DeepSeek（json_object 模式）
  → 原始 JSON 文本
  → BaseAnswer.model_validate_json() 校验
      ├─ 通过 → 返回 BaseAnswer 实例
      └─ 失败 → RuntimeError → cli 捕获 → 红色错误 + exit(1)
  → Rich 打印 summary / content
```

### 4.3 设计原则（面试会被问）

- **依赖单向**：加 Web 界面时只新增一个交互层，业务层与数据层不动。这是「换模型不改业务代码」（v0.4）和「加 Web 不改核心」（v1.0）的前提。
- **契约先行**：LLM 输出不可控，用 Pydantic 在校验边界一刀切，把不确定性挡在业务层之外。
- **配置与代码分离**：密钥只存在 `.env`，代码里只出现 `os.getenv`。

---

## 5. 技术栈

### 5.1 已用（v0.2）

| 技术 | 作用 | 需要能讲清的点 |
|---|---|---|
| Python 3.10+ | 主体语言 | 类型注解、包与相对导入、`python -m` 机制 |
| Typer | CLI 框架 | 命令注册、`Argument`、单命令模式陷阱、`typer.Exit` |
| Rich | 终端输出 | `Console`、markup 语法 |
| Pydantic v2 | 结构化校验 | `BaseModel`、`Field`、`model_validate_json`、`ValidationError` |
| python-dotenv | 配置 | `load_dotenv()`、`.env` / `.env.example` 分离 |
| openai SDK | 调模型 | OpenAI 兼容协议、`response_format=json_object`、`temperature` |
| venv / pip | 环境 | 依赖隔离、`requirements.txt` |
| Git | 版本 | 语义化提交、tag、`.gitignore` |
| logging（标准库） | 分级日志 | Logger / Handler / Formatter、级别阈值、`propagate`、按天分文件 |

### 5.2 规划引入

| 技术 | 版本 | 用途 | 学习重点 |
|---|---|---|---|
| LangGraph | v0.3 | Agent 编排 | State、Node、Edge、条件边、循环上限 |
| Function Calling | v0.3 | 工具调用 | tools schema、tool_calls 回传、多轮 tool 消息闭环 |
| JSON / SQLite | v0.4 | 会话持久化 | 序列化、schema 迁移、并发写 |
| ABC / Protocol | v0.5 | 多模型抽象 | 抽象基类 vs 协议、依赖倒置 |
| Chroma + Embedding | v0.6 | 向量检索 | 分块、embedding、相似度、top-k、召回评估 |
| tree-sitter | v0.7 | 代码语义分块 | AST、节点遍历、按函数/类切块 |
| 自建 Trace | v0.8 | 可观测 | 每步入参/出参/耗时、链路 ID |
| pytest + coverage | v0.9 | 测试 | fixture、mock LLM、覆盖率 |
| GitHub Actions | v0.9 | CI | workflow、缓存、矩阵 |
| pyinstaller / setuptools | v1.0 | 分发 | 入口点、打包 |

---

## 6. 版本路线图（统一版）

### 6.1 先说清楚一个冲突

历史上存在两份不一致的路线：

- `docs/项目计划.md`：v0.2 = 退出单命令模式 + 日志；v0.3 = 多轮对话；v0.4 = 多模型；v0.5 = RAG；v0.6 = 工程化
- 早期学习路线 / 旧交接书：v0.2 = LangGraph 单工具 Agent；v0.3 = 文本 RAG；v0.4 = 代码 RAG；v0.5 = 多工具；v0.6 = Trace + 评估

**本文档采用合并版，作为唯一口径。** 合并依据三条：

1. 旧版 v0.2 直接上 LangGraph，跳过了「基础设施」和「多轮对话」，Agent 没有历史记忆会变成一次性问答，体验断掉；
2. 旧版把「文本 RAG」和「代码 RAG」拆两版，但文本 RAG 对求职几乎无增量，收益集中在代码语义分块；
3. 新版保持「一版最多 2 个新技术点」，且每一版都能独立跑、独立演示、独立打 tag。

### 6.2 路线表

| 版本 | 主题 | 新增技术点（≤2） | 核心产出 | 状态 |
|---|---|---|---|---|
| v0.1 | 基础闭环 | Typer / Pydantic / dotenv / Rich | CLI 调 LLM，结构化返回 | ✅ 已封版 |
| v0.2 | 工程底座 | logging + 异常分层 | `version` / `ask` 双子命令、日志落文件、三类错误区分、修 3.6 的 4 条代码缺陷 + 1 条文档修正 | 🟡 代码完成，待 tag |
| v0.3 | Agent 骨架 | LangGraph + Function Calling | `read_file` 工具，Agent 自主决定是否调用 | ⬜ 下一步 |
| v0.4 | 会话记忆 | JSON/SQLite 持久化 | 多轮上下文、`history` 查看/清空、重启不丢 | ⬜ |
| v0.5 | 多模型 | ABC/Protocol 抽象 | `BaseLLM` 统一 `chat()`，改 env 换厂商 | ⬜ |
| v0.6 | 文本 RAG | Chroma + Embedding | `ingest` 入库 + `ask --rag` 检索问答 | ⬜ |
| v0.7 | 代码 RAG ⭐ | tree-sitter | 按函数/类语义分块，代码库问答 | ⬜ |
| v0.8 | 多工具 + Trace | 多节点编排 + 自建 trace | 代码查看/解释/单测生成 + 全链路日志 | ⬜ |
| v0.9 | 质量 | pytest + CI | 覆盖率 ≥70%，Actions 绿 | ⬜ |
| v1.0 | 交付 | 打包 + 文档 | 可安装包、README、演示 | ⬜ |

> ⭐ v0.7 是整个项目的技术制高点，也是最值钱的面试谈资。前面所有版本都是在为它搭地基。

### 6.3 各版验收标准（硬指标，不达标不算完成）

| 版本 | 验收标准 |
|---|---|
| v0.2 | `python -m src.code_agent version` 输出版本号；`... ask "问题"` 正常；`logs/` 下生成按天分文件日志；网络错误/配置错误/格式错误提示文案不同；3.6 的 4 条代码缺陷 + 1 条文档修正全部完成 |
| v0.3 | Agent 对「读一下 README 讲了什么」会自动调 `read_file`，对「解释什么是 Pydantic」不调工具；工具调用链路在日志里可见 |
| v0.4 | 连续问「它刚才说的第二点再展开」，模型能引用上文；关闭终端重开，`history` 仍能看到上一轮；`history --clear` 能清空 |
| v0.5 | 只改 `.env` 的 `LLM_PROVIDER`，从 DeepSeek 切到另一个兼容厂商，`cli.py` / `llm.py` 业务代码零改动 |
| v0.6 | `ingest docs/` 后再问「本项目的分层架构是什么」，回答能引用文档原文片段而非泛泛而谈 |
| v0.7 | `ingest` 一个真实仓库；问「`LLMClient.chat` 做了什么」，检索出的 chunk 边界落在函数内部而不是半句话；能说出与文本分块相比的召回差异 |
| v0.8 | 一次任务能在 trace 里看到 ≥3 步：思考→工具入参→工具结果→最终答案，带耗时 |
| v0.9 | `pytest` 全绿，覆盖率 ≥70%，PR 触发 Actions 通过 |
| v1.0 | 别人 `pip install` 后 `mini-code-agent ask "..."` 能跑通；README 有截图和 3 行上手 |

### 6.4 时间锚点（假设，按需修正）

| 时间 | 目标 |
|---|---|
| 11 月中～11 月底 | v0.2 + v0.3（工程底座 + Agent 骨架） |
| 12 月 | v0.4 + v0.5（记忆 + 多模型） |
| 12 月底～1 月初 | v0.6 + v0.7（RAG + 代码 RAG，核心攻坚） |
| 期末周 | 降速，只维护文档 |
| 寒假前两周 | v0.8 + v0.9 + v1.0 收口 + 简历 + 面试题 |
| 寒假 | 投递 |

**降级预案**：若时间不够，砍到 v0.7 收口即可写简历（已是完整代码 Agent）。v0.8 之后都是加分项。

---

## 7. 工程规范

### 7.1 目录结构

```text
mini_code_agent/
├── src/code_agent/        # 源码（6 个文件，分层见 4.1）
├── dev-log/               # 版本开发复盘，vX.Y.md
├── docs/                  # architecture.md / faq.md / PROJECT_CONTEXT.md / STATE.md / screenshots/
├── notes/                 # 单项技术笔记，typer.md / pydantic.md / dotenv.md / python-package.md / logging.md / exceptions.md
├── logs/                  # 运行日志（v0.2 新增，gitignore）
├── tests/                 # 单元测试（v0.9）
├── .env / .env.example / .gitignore / CHANGELOG.md / README.md / requirements.txt
```

### 7.2 Git 规范

- 单分支 `master` 直提；超过 2 天的功能才开 `feature/<版本>-<简述>` 短分支，1～3 天内合并删除
- 提交前缀只用六个：`feat:` / `fix:` / `docs:` / `refactor:` / `test:` / `chore:`
- 一次提交只做一件事；代码（feat）和文档（docs）分开提交
- 描述用祈使句、小写开头、不加句号、≤72 字符
- 每版封版打 annotated tag：`git tag -a v0.X -m "..."`
- 依赖变更后重新 `pip freeze > requirements.txt`

### 7.3 文档分工（三者不混）

| 文档 | 写什么 | 读者 |
|---|---|---|
| `dev-log/vX.Y.md` | 目标/踩坑/选型理由/遗留/下一步 | 自己 |
| `notes/<技术点>.md` | 我用到的代码 / 我的理解 / 踩坑 / 参考 | 自己 |
| `docs/faq.md` | 跨版本通用问题的现象/原因/解决/规避 | 自己 |
| `docs/architecture.md` | 分层、数据流、选型，不写怎么用 | 面试官 |
| `README.md` | 是什么、怎么跑、版本进度、截图，≤80 行 | 面试官 |
| `CHANGELOG.md` | 倒序版本清单，只写结果不写过程 | 使用者 |
| `docs/PROJECT_CONTEXT.md` | 本文，AI 交接用 | AI |

### 7.4 封版流程（每版固定动作）

```text
开发编码 → 本地自测跑通 → 补 dev-log/vX.Y.md → 更新 README 版本进度
→ 更新 CHANGELOG → 新坑进 docs/faq.md → 新知识进 notes/
→ 更新本文件（3、6、12 节）→ git commit（代码/文档分开）→ git tag → 封版
```

### 7.5 文档写作规范

一个 `#` 一级标题；`##` 小节不跳级；代码块标语言（python/bash/json/text），报错用 `text` 保留原样；表格用标准竖线；行内关键词加粗、命令和变量用反引号；缺失信息写「待补充」，**不编造**。

---

## 8. 踩坑档案

| # | 坑 | 现象 | 原因 | 解决 |
|---|---|---|---|---|
| 1 | Typer 单命令模式 | `... ask "问题"` 报 `Got unexpected extra argument(s)` | 只注册一个命令时 Typer 隐去命令名，`ask` 被当成参数值 | v0.1 临时去掉 `ask`；v0.2 加第二条子命令自动退出单命令模式 |
| 2 | 相对导入 | `python cli.py` 报 `attempted relative import with no known parent package` | 单文件运行视为独立脚本，`.` 无父包上下文 | 统一 `python -m src.code_agent`，禁止直接跑包内文件 |
| 3 | Pydantic 类名拼错 | `ModuleNotFoundError` | `ValidationError` 误写为 `ValiadationError` | 对照官方文档；IDE 自动补全 |
| 4 | `.env` 不生效 | 认证失败，提示缺 Key | 没复制模板 / 变量名大小写不符 / 文件不在根目录 / 等号旁有空格 | 复制 `.env.example`；核对变量名；等号两侧无空格 |

**预防清单**：新开终端必做「进根目录 → 激活 venv → 再跑」；密钥只进 `.env`；改动前先读现状再改；报错先读提示，失败两次换方案；只改被点名范围。

---

## 9. 已知限制与待补充

| 项 | 状态 |
|---|---|
| 无多轮对话 | v0.4 解决 |
| 无日志 | ✅ v0.2 已解决 |
| 无测试 | v0.9 解决 |
| 无截图 | ✅ 已补 `docs/screenshots/v0.1.png` |
| CHANGELOG v0.1 日期 | ✅ 已补（2026-10-29） |
| 日志级别写死 | v0.2 遗留，后续改为环境变量控制 |
| 日志无清理策略 | v0.2 遗留，按天分文件但不会自动删除 |
| 开源协议 | 待定（README 现写「MIT，待补充」） |
| 隐私自查 | 仓库转公开前必须全量检查文档/注释/截图，剔除姓名学号手机号；提交邮箱用 GitHub 匿名转发地址 |

---

## 10. AI 协作准则（读这份文档的 agent 请遵守）

**默认行为**

1. 已知信息不重复确认，直接从「当前状态 + 下一步」往下推。
2. 讲方案先给**思路 + 取舍**，再给代码；代码只给改动片段，不给整文件重写。
3. 涉及新概念时，先用本项目现有代码举例，再引官方文档。
4. 结论先行，不写「好的，我来帮你」这类过渡句。
5. 每次给完方案，补一句「这一步的验收标准是什么」。

**禁止行为**

1. 不要一次性甩出整个版本的完整实现——这是「干中学」项目，代劳等于毁掉学习价值。
2. 不要引入当前版本用不到的依赖。
3. 不要改 `.env`、不要打印密钥、不要把密钥写进代码或文档。
4. 不要跳版本（不许在 v0.2 里顺手写 LangGraph）。
5. 不确定的事实标注「待确认」，不要猜。

**代码风格**

4 空格缩进；全程类型注解；包内导入用 `from .xxx`；异常必须分类不可一律 `Exception`；函数单一职责。

**可读性优先（因为我的开发基础较弱，这一点优先于"代码优雅"）**

1. 宁可多写两行，不要一行的链式调用里塞三个概念——我要能逐行读懂自己项目里的每一行。
2. 不要用高级语法炫技（海象运算符、嵌套推导式、装饰器魔法、`functools.partial` 拼装），除非我明确要求。
3. 每引入一个新写法，在代码上方加一行中文注释说明"为什么这么写"，不要只写"这行做什么"。
4. 拿不准我是否看得懂时，选更笨但更直白的写法。
5. 不要为了短而牺牲可读性；本项目不做体积优化。

---

## 11. 高频问题索引

| 我会问什么 | 去哪找答案 |
|---|---|
| 现在做到哪了、下一步做什么 | 3.1 / 6.2 / 6.4 |
| 这个文件是干什么的 | 3.2 / 3.3 |
| 为什么这么分层 | 4.1 / 4.3 |
| 下一版具体怎么实现 | 6.2 / 6.3 |
| 这个报错怎么解 | 8 |
| 该不该引入某个库 | 5.2（不在表里的就是要商量） |
| 提交信息怎么写 | 7.2 |
| 面试怎么讲这个项目 | 2.2 / 2.5 / 4.3 / 6.3 |
| 学习和开发的节奏怎么排 | 6.4 |

---

## 12. 变更记录

| 版本 | 日期 | 变更 |
|---|---|---|
| v2.2 | 2026-12-16 | v0.2 文档收口：状态、代码清单、实现细节、缺陷留档、路线图状态、已知限制全量对齐 |
| v2.1 | 2026-12-04 | 修正 tests 缺陷状态与 v0.1 截图状态；删除已移除的 `docs/CONTEXT_OPS.md` 三处引用；v0.2 缺陷口径统一为「4 条代码缺陷 + 1 条文档修正」 |
| v2.0 | 2026-11-13 | 重构为可直接粘贴的交接书；补真实代码细节与代码级缺陷；统一冲突的双路线图；新增 AI 协作准则 |
| v1.0 | 2026-10 底 | 初版交接书（v0.1 收尾时） |

> 封版时只需更新：3.1（版本信息）、3.6（缺陷）、6.2（状态列）、12（变更记录）。
