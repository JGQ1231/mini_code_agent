# 架构设计文档
> 基于 mini_code_agent v0.2 版本，说明项目分层结构、模块职责边界、技术选型逻辑与设计原则，作为后续版本迭代的架构基线。

## 1. 我用到的代码
### 项目目录结构
```text
mini_code_agent/
├── src/code_agent/
│   ├── __init__.py    # 包标记 + __version__
│   ├── __main__.py    # 包启动入口
│   ├── cli.py         # 交互层：命令注册、输出、退出码
│   ├── llm.py         # 业务层：模型调用、异常分类、剥围栏
│   ├── log.py         # 横切：日志工厂，按天落文件
│   └── schemas.py     # 数据层：结构体定义
├── logs/              # 运行日志（gitignore）
├── .env
├── .env.example
├── .gitignore
└── requirements.txt
```

### 分层调用关系（代码示意）
```python
# cli.py 调用 llm.py（交互层 → 业务层）
from .llm import ConfigError, FormatError, LLMClient, NetworkError

# llm.py 调用 schemas.py（业务层 → 数据层）
from .schemas import BaseAnswer

# cli.py 与 llm.py 都可以用 log.py（横切基础设施，不参与三层单向依赖）
from .log import create_logger
```

### 包启动入口
```python
# __main__.py
from .cli import app

if __name__ == "__main__":
    app()
```

## 2. 我的理解
1. **三层分层架构**
    项目采用自底向上的三层结构，职责单一、单向依赖：
    - 数据层（schemas.py）：定义数据模型与校验规则，不依赖任何业务逻辑，是最底层的“数据契约”。
    - 业务层（llm.py）：封装核心业务能力——大模型调用、配置读取、异常处理，只依赖数据层，不关心上层用什么方式交互。
    - 交互层（cli.py）：负责终端用户交互、命令解析、结果美化输出，只调用业务层，不触碰底层请求细节。
    单向依赖的好处是：后续想新增 Web 界面、GUI 界面，只需要新增交互层，业务层和数据层完全不用改动。

2. **配置与代码分离原则**
    密钥、模型地址等配置全部放在 `.env` 文件中，代码只通过 `os.getenv()` 读取，不硬编码任何敏感信息。既保证了密钥安全，也方便在不同环境（本地、部署）切换配置，不用改源码。

3. **包结构设计**
    所有源码放在 `src/code_agent` 包下，通过 `__init__.py` 标记为 Python 包，统一用 `-m` 模块方式启动。好处是模块导入规范、相对导入清晰，后续新增模块（如 rag、agent）可以直接在包内扩展，目录结构不会混乱。

4. **异常分层设计（v0.2 重做）**
    v0.1 把所有错误统一包成 `RuntimeError`，上层无法区分「密钥错」「断网」「模型乱回」。v0.2 在 llm.py 定义三个业务异常：`ConfigError` / `NetworkError` / `FormatError`，分别对应退出码 3 / 4 / 5，`RuntimeError` 只作为未知错误的兜底（退出码 1）。
    关键取舍：**交互层不 import openai 的异常类**，SDK 细节由业务层处理掉，将来换厂商 `cli.py` 零改动。
    另一个细节：`except` 里 `APITimeoutError` 必须写在 `APIConnectionError` 之前——前者是后者的子类，写反了超时会被连接分支截走，日志里就再也分不清「超时」和「连不上」。

5. **日志设计（v0.2 新增）**
    - 标准库 `logging`，不引入第三方
    - 工厂函数 `create_logger(name)`：先 `makedirs` 建目录、判空防重复挂 handler、`propagate = False` 防重复输出
    - 只配 FileHandler，按天分文件 `logs/app-YYYYMMDD.log`；控制台继续由 Rich 独占，避免两套输出抢同一个终端
    - 级别只用于文件过滤，不用于终端；当前写死 DEBUG，后续改为环境变量控制

## 3. 踩坑
### 坑1：包结构不规范导致相对导入失效
#### 报错信息
```text
ImportError: attempted relative import with no known parent package
```
#### 现象
初期直接把 py 文件堆在根目录，相对导入一直报错。
#### 原因
没有遵循 Python 包规范，缺少包标记文件、启动方式不是模块模式，Python 无法识别包层级。
#### 解决
统一使用 `src/code_agent` 包结构，补充 `__init__.py` 和 `__main__.py`，全部通过 `python -m` 模块方式启动，相对导入完全正常。

### 坑2：交互层和业务层混写导致扩展困难
#### 现象
初期把 LLM 调用逻辑直接写在 cli.py 里，代码很短但想加新功能时要改很多地方。
#### 原因
没有分层，交互逻辑和业务逻辑耦合在一起，后续新增功能会导致单文件越来越臃肿。
#### 解决
拆分为 schemas / llm / cli 三层，每层职责单一，后续新增能力只需要在对应层级扩展。

### 坑3：单命令模式属于交互层设计问题
#### 现象
只有一个 ask 命令时，Typer 自动进入单命令模式，和预期的子命令用法不符。
#### 原因
架构分层没问题，但 CLI 层的命令数量触发了框架的隐式行为，属于交互层的框架特性坑，不影响底层架构。
#### 解决
v0.2 新增 `version` 子命令后退出单命令模式，底层业务代码无需修改，体现了分层解耦的优势。

## 4. 参考
- Python 包结构规范：Python 官方文档 模块与包
- 分层架构设计原则：单一职责原则
- 项目内参考：`src/code_agent/schemas.py`、`src/code_agent/llm.py`、`src/code_agent/cli.py`