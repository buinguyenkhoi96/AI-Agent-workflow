"""
CLI Interface - Typer-based command-line interface for the agentic coding workflow.

Allows the user to enter goals, approve/edit plans, and run the agent pipeline
with Rich-formatted progress output.
"""

import sys
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from ai_agent_cli.core.llm_client import BaseLLMClient, create_llm_client
from ai_agent_cli.core.orchestrator import Orchestrator
from ai_agent_cli.core.state import WorkflowState

# Default workspace: ai_agent_cli/workspace
DEFAULT_WORKSPACE = Path(__file__).resolve().parent.parent / "workspace"

app = typer.Typer(
    name="ai-agent",
    help="Agentic AI coding workflow - plan, implement, and test code with human-in-the-loop.",
)
console = Console()


def _ensure_workspace(path: Path) -> Path:
    """Ensure workspace directory exists."""
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def _display_plan(tasks: list[str]) -> None:
    """Display the generated plan using Rich formatting."""
    console.print()
    console.print("[bold]Generated Plan:[/bold]")
    console.print()
    table = Table(show_header=False)
    table.add_column("", style="cyan", width=4)
    table.add_column("Task", style="white")
    for i, task in enumerate(tasks, start=1):
        table.add_row(str(i) + ".", task)
    console.print(table)
    console.print()


def _edit_tasks_interactive(tasks: list[str]) -> list[str]:
    """
    Allow user to edit tasks interactively.
    Commands: add, remove <n>, edit <n> <text>, done
    """
    current = list(tasks)
    console.print("[dim]Enter commands: add, remove <n>, edit <n> <text>, or 'done' to finish[/dim]")
    while True:
        line = Prompt.ask("[bold blue]edit>[/bold blue]").strip()
        if not line:
            continue
        if line.lower() == "done":
            break
        parts = line.split(maxsplit=2)
        cmd = parts[0].lower()
        if cmd == "add":
            text = parts[1] if len(parts) > 1 else Prompt.ask("New task")
            current.append(text)
            console.print(f"[green]Added:[/green] {text}")
        elif cmd == "remove" and len(parts) >= 2:
            try:
                n = int(parts[1])
                if 1 <= n <= len(current):
                    removed = current.pop(n - 1)
                    console.print(f"[yellow]Removed:[/yellow] {removed}")
                else:
                    console.print("[red]Invalid task number[/red]")
            except ValueError:
                console.print("[red]Usage: remove <task_number>[/red]")
        elif cmd == "edit" and len(parts) >= 3:
            try:
                n = int(parts[1])
                text = parts[2]
                if 1 <= n <= len(current):
                    current[n - 1] = text
                    console.print(f"[green]Updated {n}:[/green] {text}")
                else:
                    console.print("[red]Invalid task number[/red]")
            except ValueError:
                console.print("[red]Usage: edit <task_number> <new_text>[/red]")
        else:
            console.print("[dim]Commands: add, remove <n>, edit <n> <text>, done[/dim]")
    return current


def _get_plan_approval(tasks: list[str]) -> tuple[bool, list[str]]:
    """
    Prompt user to approve, reject, or edit the plan.
    Returns (approved, final_tasks).
    """
    while True:
        choice = Prompt.ask(
            "[bold]Approve plan?[/bold] [green](y)[/green]/[red](n)[/red]/[yellow](edit)[/yellow]",
            default="y",
        ).strip().lower()
        if choice in ("y", "yes"):
            return True, tasks
        if choice in ("n", "no"):
            return False, tasks
        if choice == "edit":
            tasks = _edit_tasks_interactive(tasks)
            _display_plan(tasks)
        else:
            console.print("[yellow]Please enter y, n, or edit[/yellow]")


def run_workflow(goal: str, workspace: Path, llm_client: BaseLLMClient) -> int:
    """
    Main workflow: plan -> approve -> execute.
    Returns exit code (0 = success, 1 = failure).
    """
    workspace = _ensure_workspace(workspace)
    orch = Orchestrator(llm_client=llm_client, workspace_path=workspace, console=console)

    # 1. Generate plan
    console.print("[bold blue]→ Planner generating task list...[/bold blue]")
    try:
        tasks = orch.create_plan(goal)
    except Exception as e:
        console.print(f"[bold red]Error generating plan:[/bold red] {e}")
        return 1

    if not tasks:
        console.print("[bold red]Planner returned no tasks.[/bold red]")
        return 1

    _display_plan(tasks)

    # 2. Human-in-the-loop: approve/edit
    approved, final_tasks = _get_plan_approval(tasks)
    if not approved:
        console.print("[yellow]Plan rejected. Exiting.[/yellow]")
        return 0

    console.print("[bold green]✓ Plan approved[/bold green]")
    console.print()

    # 3. Execute workflow
    state = WorkflowState(goal=goal, tasks=final_tasks)
    try:
        orch.run_workflow(state)
    except KeyboardInterrupt:
        console.print("\n[yellow]Interrupted by user.[/yellow]")
        return 130
    except Exception as e:
        console.print(f"[bold red]Error during execution:[/bold red] {e}")
        return 1

    console.print()
    console.print("[bold green]✓ All tasks complete[/bold green]")
    return 0


@app.callback(invoke_without_command=True)
def main(
    ctx: typer.Context,
    goal: str = typer.Argument(None, help="Your development goal (e.g., 'build a todo API using FastAPI')"),
    workspace: Path = typer.Option(
        DEFAULT_WORKSPACE,
        "--workspace",
        "-w",
        path_type=Path,
        help="Workspace directory for generated code",
    ),
    api_key: str = typer.Option(None, "--api-key", "-k", help="OpenAI-compatible API key (or set OPENAI_API_KEY)"),
    base_url: str = typer.Option(None, "--base-url", help="Override API base URL (e.g., for Ollama)"),
    model: str = typer.Option(None, "--model", "-m", help="Model name (e.g., gpt-4o-mini)"),
) -> None:
    """
    Run the agentic coding workflow for a given goal.
    Usage: ai-agent "build a todo API using FastAPI"
    """
    if ctx.invoked_subcommand is not None:
        return
    if not goal:
        console.print("[bold red]Error:[/bold red] Goal is required.")
        console.print('Usage: ai-agent "your development goal"')
        raise typer.Exit(1)

    try:
        llm_client = create_llm_client(api_key=api_key, base_url=base_url, model=model)
    except ValueError as e:
        console.print(f"[bold red]{e}[/bold red]")
        raise typer.Exit(1)

    exit_code = run_workflow(goal, workspace, llm_client)
    raise typer.Exit(exit_code)


def run_cli() -> None:
    """Entry point for console script."""
    app()


if __name__ == "__main__":
    app()
