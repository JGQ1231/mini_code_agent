# logging 学习笔记

> 对应版本：v0.2。标准库 `logging` 的四个概念、阈值机制、落文件方式，以及本项目踩过的坑。

## 1. 我用到的代码

### 工厂函数（src/code_agent/log.py）

```python
import logging
import os
from datetime import datetime

LOG_DIR = "logs"


def _today_log_file() -> str:
    day = datetime.now().strftime("%Y%m%d")
    return os.path.join(LOG_DIR, "app-" + day + ".log")


def create_logger(name: str) -> logging.Logger:
    logger = logging.getLogger(name)

    # 同名 Logger 全局唯一，重复调用会拿到同一个对象；不判重就会重复挂 handler
    if logger.handlers:
        return logger

    os.makedirs(LOG_DIR, exist_ok=True)

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    file_handler = logging.FileHandler(_today_log_file(), encoding="utf-8")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)

    logger.setLevel(logging.DEBUG)
    logger.propagate = False
    return logger
```

### 使用方式（llm.py 的 chat()）

```python
logger = create_logger(__name__)

logger.debug("准备请求：模型=%s 问题长度=%d", self.model, len(user_question))
logger.info("模型=%s 耗时=%.2f秒 prompt_tokens=%d completion_tokens=%d", ...)
logger.warning("模型返回带了 markdown 围栏，已自动剥掉")
logger.error("鉴权失败：%s", e)
```

日志落在 `logs/app-YYYYMMDD.log`，一行长这样：

```text
2026-12-16 14:47:41,748 | INFO | src.code_agent.llm | 模型=deepseek-chat 耗时=1.04秒 prompt_tokens=77 completion_tokens=57
```

## 2. 我的理解

1. **四个角色**
   - Logger：日志入口，按名字区分来源（本项目传 `__name__`）
   - Handler：决定写到哪（文件、控制台、网络）
   - Formatter：决定长什么样（时间 | 级别 | 模块名 | 消息）
   - Level：决定一条日志重不重要

2. **级别是阈值，不是标签**
   数值：DEBUG 10、INFO 20、WARNING 30、ERROR 40、CRITICAL 50。
   `setLevel(30)` 表示「30 及以上才写」，所以 DEBUG/INFO 在写之前就被丢掉，连字符串格式化都不会做。
   阈值可以填任意整数（比如 25），但不等于某个标准级别时效果和相邻档一样，没有意义。

3. **过滤是两级的**
   一条日志要落地，得同时通过 logger 的阈值和 handler 的阈值。本项目只设了 logger，handler 用默认值（全收）。

4. **`propagate = False` 的意义**
   日志默认会往上级 logger 传，最后到 root。root 上如果有 handler，同一条就会输出第二遍。关掉传播，保证「谁配置的谁负责」。

5. **为什么只落文件**
   Rich 在管终端画面，再加 StreamHandler 会互相打断。日志追求事后可追溯，不追求当场看。

6. **级别怎么选（三条判据）**
   - 这次失败了 → ERROR
   - 没失败但偏离预期 → WARNING
   - 每次成功都有的必要事实 → INFO
   - 只有深挖才看的细节 → DEBUG

## 3. 踩坑

### 坑1：Windows 上中文日志乱码

- 现象：文件里的中文用 `Get-Content` 读出来是「娴娴瘸」
- 原因：PowerShell 5 对无 BOM 文件默认按 GBK 解码；Python 写的是 UTF-8
- 解决：读的时候 `Get-Content -Encoding UTF8`；写的时候 `FileHandler(..., encoding="utf-8")`
- 不要：给文件加 BOM 去迁就读取端

### 坑2：同一条日志写了两三遍

- 原因：每次调用工厂都 `addHandler`，而同名 Logger 是同一个对象
- 解决：进函数先 `if logger.handlers: return logger`

### 坑3：import 就建目录、开文件

- 原因：把 `create_logger()` 写在模块顶层，`import` 时立刻执行
- 解决：放进 `chat()` 里，只在真正要记日志时创建
- 这是「import 期副作用」的又一个例子，和 v0.1 的模块级 `LLMClient()` 是同一类问题

### 坑4：`logger.info(f"...")` 和 `logger.info("...%s", x)` 的区别

- f-string 会**立刻**拼好字符串，级别不够时这次拼接白做
- `%s` 传参是惰性格式化，级别不够时只传了个参数，不拼字符串
- 级别压得越低，这个差别越明显；但参数本身（比如 `json.dumps()`）永远会先算，贵的参数要额外判断

## 4. 参考

- logging 官方文档：https://docs.python.org/zh-cn/3/library/logging.html
- logging.handlers：https://docs.python.org/zh-cn/3/library/logging.handlers.html
- 项目内参考：`src/code_agent/log.py`、`dev-log/v0.2.md`、`docs/faq.md` 坑6
