import typer
from rich.console import Console
from . import __version__
from .llm import LLMClient

app = typer.Typer(help="Mini Code Agent - 本地代码智能助手")
console = Console()

@app.command()
def ask(question: str = typer.Argument(..., help="要提问的问题")):
    console.print("[bold blue]正在思考中...[/bold blue]")
    # 每次命令新建 client：v0.2 一条命令一个进程、只问一次，复用没有收益；放在这里也保证 import 时不碰密钥
    llm_client = LLMClient()
    try:
        answer = llm_client.chat(question)
        console.print("\n[bold green]总结：[/bold green]", answer.summary)
        console.print("\n[bold green]详细内容：[/bold green]")
        console.print(answer.content)
    except RuntimeError as e:
        console.print(f"[bold red]错误：[/bold red] {e}", err=True)
        raise typer.Exit(code=1)

@app.command()
def version() -> None:
    # 版本号只从 __init__.py 的 __version__ 读，以后改版本只改一处
    console.print(__version__)
