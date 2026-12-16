# FAQ 常见问题
> 基于 mini_code_agent v0.2，汇总开发、运行阶段高频报错与解决方案，作为快速排错手册。

## 1. 我用到的代码
### 标准启动命令（PowerShell）
```powershell
python -m src.code_agent version
python -m src.code_agent ask "你的问题"
```

### .env 读取代码片段
```python
load_dotenv()
api_key = os.getenv("LLM_API_KEY")
if not api_key:
    raise ConfigError("没有找到 LLM_API_KEY，请检查项目根目录的 .env")
self.client = OpenAI(api_key=api_key, base_url=os.getenv("LLM_BASE_URL"))
```

### 解析前的围栏清洗 + 格式校验
```python
cleaned_text, stripped = strip_json_fence(result_text)
if stripped:
    logger.warning("模型返回带了 markdown 围栏，已自动剥掉")

try:
    result = BaseAnswer.model_validate_json(cleaned_text)
except ValidationError as e:
    raise FormatError("模型返回不是约定的 JSON 结构") from e
```

## 2. 我的理解
1. **FAQ定位**
    FAQ 和 dev-log、notes 不同，它不记录学习过程，只沉淀可复用的故障现象、原因、处理步骤，以后再踩相同坑直接查阅，不用重新复盘。
2. **高频问题归类**
    主要分为四类：包导入启动问题、Typer命令行问题、环境变量密钥问题、大模型返回校验问题，覆盖 v0.1 全部阻塞性报错。
3. **预防思路**
    很多报错根源是启动方式不规范、配置文件管理不规范、对框架隐式特性（Typer单命令模式）不了解。
4. **迭代规则**
    后续 v0.2、v0.3 遇到新报错，直接追加到这份文档，保持一份统一排错清单。

## 3. 踩坑
### 坑1：相对导入报错
#### 报错信息
```text
ImportError: attempted relative import with no known parent package
```
#### 现象
直接运行 cli.py，或者在非项目根目录执行启动命令。
#### 原因
Python 无法识别包层级，`.` 相对导入没有父包上下文。
#### 解决
必须在项目根目录，使用 `python -m src.code_agent` 方式启动，禁止直接 `python src/code_agent/cli.py`。

### 坑2：Typer单命令模式传参报错
#### 报错信息
```text
Usage: python -m src.code_agent [OPTIONS] {question}
Try 'python -m src.code_agent --help' for help.

Error: Got unexpected extra argument(s) (xxx)
```
#### 现象
输入 `python -m src.code_agent ask "xxx"` 报错。
#### 原因
只注册一条命令触发Typer单命令模式，ask不再是子命令。
#### 解决
v0.2 已解决：新增 `version` 子命令后自动退出单命令模式，`ask` 恢复为标准子命令。现在必须写 `python -m src.code_agent ask "问题"`。

### 坑3：API Key 不生效，提示缺少密钥
#### 报错信息
```text
配置错误： 没有找到 LLM_API_KEY，请检查项目根目录的 .env
```
（退出码 3）
#### 现象
程序正常启动，调用接口时报认证失败。
#### 原因
只改了 `.env.example`、`.env` 文件不存在、变量名大小写不一致、等号两侧带空格、文件不在根目录。
#### 解决
复制 `.env.example` → `.env`，填入真实密钥；核对变量名；等号左右不要空格。

### 坑4：Pydantic格式校验失败
#### 报错信息
```text
1 validation error for BaseAnswer
content
  Field required [type=missing, input_value={'summary': 'xxx'}, input_type=dict]
```
#### 现象
大模型返回内容缺少字段，或者返回多余说明文字，不是纯净JSON。
#### 原因
模型随机性高，没有严格遵守JSON输出要求。
#### 解决
prompt强制要求只输出JSON；调用时开启 `response_format={"type":"json_object"}`；降低 temperature；v0.2 起解析前先用 `strip_json_fence` 剥掉 markdown 围栏，剥过记一条 warning。

### 坑5：ValidationError导入拼写错误
#### 报错信息
```text
ImportError: cannot import name 'ValiadationError' from 'pydantic'
Did you mean: 'ValidationError'?
```
#### 现象
导入异常类时报导入失败。
#### 原因
手写拼写错误。
#### 解决
修正为 `from pydantic import ValidationError`。

### 坑6：PowerShell 5 读 UTF-8 日志显示乱码
#### 报错信息
```text
2026-12-08 19:09:16,744 | INFO | smoke | info 娴娴瘸
```
#### 现象
日志里的中文用 `Get-Content` 读出来是「娴娴瘸」这类不存在的词，但文件本身没坏。
#### 原因
Windows PowerShell 5 对没有 BOM 的文件默认按系统编码（GBK）解码。Python 用 `encoding="utf-8"` 写的「测试」是 6 个字节，被按 GBK 两两拼成了别的汉字。
#### 解决
读取时显式声明编码：`Get-Content -Encoding UTF8 logs\app-20261208.log`。
#### 规避
不要给日志文件加 UTF-8 BOM 去迁就读取端（会污染数据、影响 grep 等工具）；所有读日志命令统一带 `-Encoding UTF8`。

### 坑7：Rich 15 下 `err=True` 变成 TypeError
#### 报错信息
```text
TypeError: Console.print() got an unexpected keyword argument 'err'
```
#### 现象
程序抛 `RuntimeError` 后，本该显示一行红色错误提示，结果打印一坨 traceback，最后一行是这个 TypeError。
#### 原因
`console.print(..., err=True)` 是旧版 Rich 的写法；Rich 15 的 `Console.print` 签名里已经没有 `err`（也没有 `stderr`）参数。
#### 解决
建一个专用 console：`err_console = Console(stderr=True)`，错误提示用它打印。
#### 规避
`requirements.txt` 不锁版本时，升级三方库必须把错误路径也回归一遍。v0.1 里「Pydantic 能拦住格式异常并提示」这条从未真正跑通，就是这个原因。

### 坑8：业务退出码撞上框架的 2
#### 现象
设计退出码时想把「配置错误」定为 2，结果和「命令敲错」分不清。
#### 原因
click / Typer 固定把 2 用于用法错误（`No such command 'test'` 的退出码就是 2）。
#### 解决
业务退出码从 3 起：3 配置 / 4 网络 / 5 格式，1 留给未知错误。
#### 规避
定退出码前先查框架自己占了哪些。

## 4. 参考
- Typer 官方文档：[https://typer.tiangolo.com/](https://typer.tiangolo.com/)
- Pydantic 官方文档：[https://docs.pydantic.dev/](https://docs.pydantic.dev/)
- python-dotenv 官方文档：[https://pypi.org/project/python-dotenv/](https://pypi.org/project/python-dotenv/)
- 项目内参考：`dev-log/v0.1.md`、`notes/` 下各笔记文档