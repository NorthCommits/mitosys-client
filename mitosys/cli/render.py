"""Rich-based terminal rendering for the Mitosys CLI.

render_event() and stream_and_render() are the two public functions.
Everything else is internal detail.
"""

from __future__ import annotations

from datetime import datetime

from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.spinner import Spinner
from rich.tree import Tree

from mitosys.exceptions import MitosysBackendError, MitosysNetworkError
from mitosys.models import AgentTree, MitosysEvent

console = Console()

_LOG_SKIP_PHRASES = (
    "has been born",
    "has been destroyed",
    "self-assessing",
    "proposes further division",
    "approved",
    "denied",
    "Cancer check",
    "Effort evaluator scored",
    "divided the task into",
    "spawning",
    "registered",
    "collecting",
    "removed from the registry",
)


def _ts() -> str:
    return datetime.now().strftime("%H:%M:%S")


def _print(icon: str, message: str, style: str = "") -> None:
    ts = f"[dim]{_ts()}[/dim]"
    if style:
        console.print(f"{ts} {icon}  [{style}]{message}[/{style}]")
    else:
        console.print(f"{ts} {icon}  {message}")


def _decision_badge(decision: str) -> str:
    if decision == "execute":
        return "[bold green][execute][/bold green]"
    if decision == "propose->approved":
        return "[yellow][propose[/yellow]->[bold green]approved][/bold green]"
    if decision == "propose->denied":
        return "[yellow][propose[/yellow]->[bold red]denied][/bold red]"
    if decision == "execute_after_denial":
        return "[bold dark_orange][execute_after_denial][/bold dark_orange]"
    return f"[dim]{decision}[/dim]" if decision else ""


def _render_tree_node(branch: Tree, node: AgentTree) -> None:
    hint_str = f"  [dim]hint:{node.effort_hint}[/dim]" if node.effort_hint else ""
    label = f"[cyan]{node.name}[/cyan]  {_decision_badge(node.decision)}{hint_str}"
    sub_branch = branch.add(label)
    for child in node.children:
        _render_tree_node(sub_branch, child)


def render_event(event: MitosysEvent, remaining: list[int]) -> bool:
    """Render one event to the terminal. Returns True when the stream is done."""
    raw = event.raw
    etype = event.type

    if etype == "log":
        msg = event.message or ""
        if any(phrase in msg for phrase in _LOG_SKIP_PHRASES):
            return False
        msg_lower = msg.lower()
        if "working concurrently" in msg_lower:
            _print("⚡", "All sub-agents working concurrently...", "yellow")
        elif "synthesizing" in msg_lower:
            _print("🧬", "Synthesizing final answer...", "magenta")
        elif "lifecycle complete" in msg_lower:
            _print("✅", "[bold green]Lifecycle complete[/bold green]")
        else:
            _print("🧠", msg)

    elif etype == "effort":
        rd = raw.get("recursion_depth", 0)
        score = raw.get("score", "?")
        breadth = raw.get("breadth", "?")
        depth_val = raw.get("depth", "?")
        agents = raw.get("recommended_agents", "?")
        reasoning = raw.get("reasoning", "")
        depth_prefix = f"[dim][depth {rd}][/dim] " if rd else ""
        plural = "s" if agents != 1 else ""
        _print(
            "🎯",
            f"{depth_prefix}Effort score: [bold yellow]{score}/10[/bold yellow]  "
            f"[dim](breadth {breadth} x depth {depth_val})[/dim]  ->  "
            f"[bold]{agents} agent{plural}[/bold]",
        )
        if reasoning:
            console.print(f'           [dim]"{reasoning}"[/dim]')

    elif etype == "self_assessment":
        agent = raw.get("agent", "?")
        decision = raw.get("decision", "")
        effort = raw.get("effort")
        proposed = raw.get("proposed_children")
        if decision == "execute":
            _print("🔍", f"[cyan]{agent}[/cyan]  ->  [green]will execute directly[/green]")
        else:
            extra = ""
            if effort is not None and proposed is not None:
                extra = f"  [dim](effort {effort}, wants {proposed} children)[/dim]"
            _print("🔍", f"[cyan]{agent}[/cyan]  ->  [yellow]proposing division[/yellow]{extra}")

    elif etype == "proposal":
        agent = raw.get("agent", "?")
        effort = raw.get("effort", "?")
        children = raw.get("proposed_children", "?")
        reasoning = raw.get("reasoning", "")
        _print("📋", f"[cyan]{agent}[/cyan] proposes division")
        console.print(f"           [dim]├[/dim] Effort: [yellow]{effort}/10[/yellow]")
        console.print(f"           [dim]├[/dim] Requested children: [bold]{children}[/bold]")
        if reasoning:
            console.print(f'           [dim]└[/dim] Reason: [dim]"{reasoning}"[/dim]')
        else:
            console.print("           [dim]└[/dim] (no reason given)")

    elif etype == "approval":
        agent = raw.get("agent", "?")
        approved = raw.get("approved", False)
        reasoning = raw.get("reasoning", "")
        if approved:
            _print("✅", f"Regulator [bold green]APPROVED[/bold green] [cyan]{agent}[/cyan]'s proposal")
        else:
            _print("🚫", f"Regulator [bold red]DENIED[/bold red] [cyan]{agent}[/cyan]'s proposal")
        if reasoning:
            console.print(f'           [dim]"{reasoning}"[/dim]')

    elif etype == "cancer_check":
        agent = raw.get("agent", "?")
        reason = raw.get("reason", "")
        _print("⚠️ ", f"[bold red]CANCER CHECK:[/bold red] [cyan]{agent}[/cyan] division refused")
        if reason:
            console.print(f'           [dim]"{reason}"[/dim]')

    elif etype == "spawn":
        agent = raw.get("agent", "?")
        parent = raw.get("parent", "")
        depth = raw.get("depth", 1)
        if depth <= 1:
            _print("🌱", f"[green]{agent}[/green] born")
        else:
            indent = "  " * (depth - 1)
            parent_note = f"  [dim][child of {parent}, depth {depth}][/dim]" if parent else ""
            console.print(f"[dim]{_ts()}[/dim] {indent}🌿  [green]{agent}[/green] born{parent_note}")

    elif etype == "subtasks":
        subtasks = raw.get("subtasks", [])
        _print("✂️ ", f"Divided into [bold]{len(subtasks)}[/bold] sub-tasks")
        for i, st in enumerate(subtasks):
            connector = "└" if i == len(subtasks) - 1 else "├"
            if isinstance(st, dict):
                text = st.get("subtask", str(st))
                hint = st.get("effort_hint")
                hint_str = f"[dim][hint:{hint}][/dim] " if hint is not None else ""
                console.print(f"           [dim]{connector}[/dim] {hint_str}{text}")
            else:
                console.print(f"           [dim]{connector}[/dim] {st}")

    elif etype == "execute":
        _print("⚡", "All sub-agents working concurrently...", "yellow")

    elif etype == "result":
        agent = raw.get("agent", "?")
        _print("✓ ", f"[cyan]{agent}[/cyan] finished")

    elif etype == "destroy":
        agent = raw.get("agent", "?")
        if "remaining" in raw:
            left = raw["remaining"]
            remaining[0] = left
        else:
            remaining[0] = max(0, remaining[0] - 1)
            left = remaining[0]
        _print("💀", f"[red]{agent}[/red] destroyed  [dim]({left} remaining)[/dim]")

    elif etype == "tree":
        agent_tree = event.tree
        if agent_tree:
            console.print()
            rich_tree = Tree(f"[bold cyan]{agent_tree.name}[/bold cyan]")
            for child in agent_tree.children:
                _render_tree_node(rich_tree, child)
            console.print(Panel(rich_tree, border_style="cyan", padding=(0, 2)))
            console.print()

    elif etype == "synthesize":
        _print("🧬", "Synthesizing final answer...", "magenta")

    elif etype == "final":
        _print("✅", "[bold green]Lifecycle complete[/bold green]")
        final_answer = raw.get("final_answer", "")
        console.print()
        console.print(Panel(
            Markdown(final_answer),
            title="[bold green]Final Answer[/bold green]",
            border_style="green",
            padding=(1, 2),
        ))

    elif etype == "done":
        return True

    elif etype == "error":
        msg = raw.get("message", "Unknown error")
        console.print()
        console.print(Panel(
            f"[red]{msg}[/red]",
            title="[bold red]Backend Error[/bold red]",
            border_style="red",
        ))
        return True

    return False


async def stream_and_render(client: object, task: str) -> None:
    """Drive client.astream(task), render every event to the console."""
    console.print()
    console.print(Panel(
        f"[bold]Task:[/bold] {task}",
        title="[bold cyan]🧬 MITOSYS[/bold cyan]",
        border_style="cyan",
        padding=(0, 2),
    ))
    console.print()

    spinner = Spinner("dots", text="[dim]Connecting to Mitosys backend...[/dim]")
    first_event = True
    remaining = [0]

    with Live(spinner, console=console, refresh_per_second=10) as live:
        try:
            async for event in client.astream(task):  # type: ignore[union-attr]
                if first_event:
                    live.stop()
                    first_event = False

                if event.type == "spawn":
                    remaining[0] += 1

                done = render_event(event, remaining)
                if done:
                    break

        except MitosysNetworkError as exc:
            if first_event:
                live.stop()
            console.print(
                f"\n[red]✗ Could not reach Mitosys backend at[/red] "
                f"[bold]{getattr(client, 'url', '?')}[/bold]\n  {exc}"
            )

        except MitosysBackendError as exc:
            if first_event:
                live.stop()
            console.print(f"\n[red]✗ Backend error {exc.status_code}:[/red] {exc}")

        except KeyboardInterrupt:
            if first_event:
                live.stop()
            console.print("\n[yellow]Aborted.[/yellow]")
