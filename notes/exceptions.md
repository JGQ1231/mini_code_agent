# 异常机制学习笔记

> 对应版本：v0.2。记录本项目里自定义异常、`try / except / raise` 的执行规则，以及按类型分层的做法。

## 1. 我用到的代码

### 三个业务异常（src/code_agent/llm.py）

```python
class ConfigError(Exception):
    # 配置问题：密钥缺失或无效、模型名或接口地址写错
    pass


class NetworkError(Exception):
    # 网络或服务端问题：连不上、超时、限流、服务端 5xx
    pass


class FormatError(Exception):
    # 模型返回的内容不符合约定的 JSON 结构
    pass
```

### 分类抛出（chat() 里）

```python
try:
    ...
except ValidationError as e:
    raise FormatError("模型返回不是约定的 JSON 结构") from e

except (AuthenticationError, PermissionDeniedError) as e:
    raise ConfigError("API Key 无效或没有权限 ...") from e

except APITimeoutError as e:          # 子类必须写在父类前面
    raise NetworkError("请求超时，请稍后重试") from e

except APIConnectionError as e:
    raise NetworkError("无法连接到服务，请检查网络或代理") from e

except APIStatusError as e:
    raise NetworkError("服务暂时不可用，请稍后重试") from e

except Exception as e:
    raise RuntimeError(f"调用大模型失败: {e}") from e
```

### 分类捕获（cli.py）

```python
try:
    llm_client = LLMClient()
    answer = llm_client.chat(question)
except ConfigError as e:
    err_console.print(f"[bold red]配置错误：[/bold red] {e}")
    raise typer.Exit(code=3)
except NetworkError as e:
    raise typer.Exit(code=4)
except FormatError as e:
    raise typer.Exit(code=5)
except RuntimeError as e:
    raise typer.Exit(code=1)
```

## 2. 我的理解

1. **`try` 只命中一个分支**
   一遇到异常就跳出 `try`，跳到第一个匹配的 `except`，后面的代码不再执行，所以一次调用不会同时进入两个分支。

2. **匹配按继承关系来**
   `except 父类` 能接住子类异常。openai 的继承链：
   `APITimeoutError → APIConnectionError → APIError → OpenAIError → Exception`。
   所以 `except` 的顺序直接决定你拿到的是哪种解释，子类必须写在父类前面。

3. **`except` 里 `raise` 的新异常不会被同级 `except` 接住**
   执行到 `except` 时已经离开 `try` 结构，新抛的异常直接往上冒泡，交给外层调用者。

4. **`e` 只在 `except` 块内有效**
   `as e` 给异常对象起了个局部名字，块结束 Python 会自动清理，出了块再引用会 `NameError`。这是为了打断异常与 traceback 的引用环。

5. **`from e` 设置因果链**
   它是 `__cause__`，traceback 里表现为 `The above exception was the direct cause of ...`。不写 `from e` 时 Python 也会把原异常挂到 `__context__`，措辞变成 `During handling of ...`。区别是「明确因果」和「碰巧在处理时又出错」。

6. **`finally` 无论成败都执行**
   适合放收尾动作（关闭资源、写结束标记）。注意它拿不到 `return` 的值，且引用 `try` 内尚未赋值的变量会 `NameError`。

7. **为什么要分三类而不是一个 `RuntimeError`**
   上层 `cli` 靠异常类型决定文案和退出码，用户看到的提示才能是「该改配置」「该查网络」「该看日志」三种不同的行动指令。

## 3. 踩坑

### 坑1：子类写在父类后面，命中不了

```python
except APIConnectionError:   # 先把超时接走了
except APITimeoutError:      # 永远不会执行
```

现象：日志里全是「连接失败」，搜不到「超时」。
解决：`APITimeoutError` 必须排在 `APIConnectionError` 之前。

### 坑2：以为 `from e` 会改变用户看到的提示

现象：加了 `from e`，终端输出、日志内容、退出码全都没变。
原因：`cli` 把异常捕获了，只打印一句话，traceback 不出现；日志也只用 `str(e)`。
结论：`from e` 是给排障和测试用的（`__cause__`、`exc_info=True`、`pytest.raises`），不是给用户看的。

### 坑3：把 `finally` 当成「成功失败都记一条」的地方

现象：想用 `finally` 保证记日志，结果失败时引用 `elapsed` 直接 `NameError`。
原因：`elapsed` 在 `try` 里赋值，失败时这一行根本没执行。
解决：成功路径记 `info`，失败路径记 `error`，一个事件一条记录。

### 坑4：业务退出码撞上框架约定

现象：配置错误定为 2，和「命令敲错」的退出码一样，分不清。
原因：click / Typer 固定把 2 用于用法错误。
解决：业务退出码从 3 起：3 配置 / 4 网络 / 5 格式，1 留给未知错误。

## 4. 参考

- Python 内置异常：https://docs.python.org/zh-cn/3/library/exceptions.html
- `raise` 语句与异常链：https://docs.python.org/zh-cn/3/reference/simple_stmts.html#the-raise-statement
- openai SDK 异常列表：`python -c "import openai; print([n for n in dir(openai) if n.endswith('Error')])"`
- 项目内参考：`src/code_agent/llm.py`、`src/code_agent/cli.py`、`dev-log/v0.2.md` 坑6~坑9
