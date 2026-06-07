from __future__ import annotations

import asyncio
import json
from typing import Optional

import typer
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from mitosys import __version__
from mitosys.client import MitosysClient
from mitosys.config import DEFAULT_BACKEND_URL, DEFAULT_TIMEOUT_SECONDS, ENV_VAR_URL
from mitosys.exceptions import MitosysBackendError, MitosysNetworkError

app = typer.Typer(
    name="mitosys",
    help="[bold cyan]Mitosys CLI[/bold cyan] — multi-agent task runner with live streaming.",
    add_completion=True,
    rich_markup_mode="rich",
)
console = Console()
err_console = Console(stderr=True)


def _make_client(url: Optional[str], timeout: int) -> MitosysClient:
    return MitosysClient(url=url or None, timeout=float(timeout))


@app.command()
def run(
    task: str = typer.Argument(..., help="The task to run through the Mitosys agent system."),
    url: Optional[str] = typer.Option(None, "--url", help="Override backend URL."),
    no_stream: bool = typer.Option(False, "--no-stream", help="Use blocking POST /run instead of streaming."),
    json_out: bool = typer.Option(False, "--json", help="Print raw JSON to stdout (implies --no-stream)."),
    timeout: int = typer.Option(DEFAULT_TIMEOUT_SECONDS, "--timeout", help="HTTP timeout in seconds."),
) -> None:
    """Run a task through the Mitosys multi-agent system with live streaming."""
    client = _make_client(url, timeout)

    if json_out or no_stream:
        _run_blocking(client, task, json_out)
    else:
        try:
            from mitosys.cli.render import stream_and_render
            asyncio.run(stream_and_render(client, task))
        except KeyboardInterrupt:
            console.print("\n[yellow]Aborted.[/yellow]")
            raise typer.Exit(1)


def _run_blocking(client: MitosysClient, task: str, json_out: bool) -> None:
    if not json_out:
        console.print()
        console.print(Panel(
            f"[bold]Task:[/bold] {task}",
            title="[bold cyan]🧬 MITOSYS[/bold cyan]",
            border_style="cyan",
            padding=(0, 2),
        ))
        console.print()
        with console.status("[dim]Running task (no-stream)...[/dim]", spinner="dots"):
            try:
                result = client.run(task)
            except MitosysNetworkError as exc:
                console.print(
                    f"[red]✗ Could not reach Mitosys backend at[/red] "
                    f"[bold]{client.url}[/bold]\n  {exc}"
                )
                raise typer.Exit(1)
            except MitosysBackendError as exc:
                console.print(f"[red]✗ Backend error {exc.status_code}:[/red] {exc}")
                raise typer.Exit(1)

        console.print(Panel(
            Markdown(result.final_answer),
            title="[bold green]Final Answer[/bold green]",
            border_style="green",
            padding=(1, 2),
        ))
    else:
        try:
            result = client.run(task)
        except MitosysNetworkError as exc:
            err_console.print(
                f"[red]✗ Could not reach Mitosys backend at[/red] "
                f"[bold]{client.url}[/bold]\n  {exc}"
            )
            raise typer.Exit(1)
        except MitosysBackendError as exc:
            err_console.print(f"[red]✗ Backend error {exc.status_code}:[/red] {exc}")
            raise typer.Exit(1)

        print(json.dumps(result.raw, indent=2))


@app.command()
def health(
    url: Optional[str] = typer.Option(None, "--url", help="Override backend URL."),
) -> None:
    """Check if the Mitosys backend is reachable."""
    client = _make_client(url, timeout=10)
    try:
        ok = asyncio.run(client.ahealth())
        if ok:
            console.print(f"[green]✓ Mitosys backend is healthy[/green] ({client.url}) — status: ok")
        else:
            console.print(f"[yellow]? Mitosys backend responded but status is not 'ok'[/yellow] ({client.url})")
    except MitosysNetworkError as exc:
        console.print(f"[red]✗ Mitosys backend is not reachable[/red] ({client.url})\n  {exc}")
        raise typer.Exit(1)
    except MitosysBackendError as exc:
        console.print(f"[red]✗ Backend error {exc.status_code}:[/red] {exc}")
        raise typer.Exit(1)


@app.command()
def version(
    url: Optional[str] = typer.Option(None, "--url", help="Override backend URL."),
) -> None:
    """Show CLI version and configured backend URL."""
    client = _make_client(url, timeout=10)
    console.print(f"[bold]mitosys[/bold] v{__version__}")
    console.print(f"Backend: [cyan]{client.url}[/cyan]")
