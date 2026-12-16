import typer
from rich.console import Console
from . import __version__
from .llm import ConfigError, FormatError, LLMClient, NetworkError

app = typer.Typer(help="Mini Code Agent - 本地代码智能助手")
console = Console()
# 错误单独走 stderr：Rich 15 的 Console.print() 已经删掉了 err 参数，只能靠 stderr=True 的 Console 区分输出流
err_console = Console(stderr=True)

@app.command()
def ask(question: str = typer.Argument(..., help="要提问的问题")):
    console.print("[bold blue]正在思考中...[/bold blue]")
    try:
        # 每次命令新建 client：v0.2 一条命令一个进程、只问一次，复用没有收益；
        # 放进 try 里是为了让缺密钥抛出的 ConfigError 也能被下面的分支接住
        llm_client = LLMClient()
        answer = llm_client.chat(question)
        console.print("\n[bold green]总结：[/bold green]", answer.summary)
        console.print("\n[bold green]详细内容：[/bold green]")
        console.print(answer.content)
    # 三类错误各给各的文案和退出码：3 配置 / 4 网络 / 5 格式；2 留给 Typer 的用法错误
    except ConfigError as e:
        err_console.print(f"[bold red]配置错误：[/bold red] {e}")
        raise typer.Exit(code=3)
    except NetworkError as e:
        err_console.print(f"[bold red]网络错误：[/bold red] {e}")
        raise typer.Exit(code=4)
    except FormatError as e:
        err_console.print(f"[bold red]格式错误：[/bold red] {e}")
        raise typer.Exit(code=5)
    except RuntimeError as e:
        err_console.print(f"[bold red]未知错误：[/bold red] {e}")
        raise typer.Exit(code=1)

@app.command()
def version() -> None:
    # 版本号只从 __init__.py 的 __version__ 读，以后改版本只改一处
    console.print(__version__)
