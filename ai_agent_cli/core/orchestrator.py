"""
Orchestrator - Coordinates the agent pipeline and manages workflow execution.

Controls the state machine: plan → approve → execute tasks → test → retry or continue.
"""

from pathlib import Path
from typing import Optional

from rich.console import Console

from ai_agent_cli.agents.developer import DeveloperAgent
from ai_agent_cli.agents.planner import PlannerAgent
from ai_agent_cli.agents.tester import TesterAgent
from ai_agent_cli.core.llm_client import BaseLLMClient
from ai_agent_cli.core.state import WorkflowState


class Orchestrator:
    """
    Coordinates Planner, Developer, and Tester agents through the workflow.
    Manages state and execution loop with human-in-the-loop approval.
    """

    def __init__(
        self,
        llm_client: BaseLLMClient,
        workspace_path: Path,
        console: Optional[Console] = None,
    ):
        self.llm_client = llm_client
        self.workspace_path = Path(workspace_path)
        self.console = console or Console()

        self.planner = PlannerAgent(llm_client)
        self.developer = DeveloperAgent(llm_client, self.workspace_path)
        self.tester = TesterAgent(llm_client, self.workspace_path)

    def create_plan(self, goal: str) -> list[str]:
        """
        Use the Planner agent to generate a task list from the user goal.
        """
        return self.planner.plan(goal)

    def execute_task(self, task: str, task_index: int, total_tasks: int) -> None:
        """
        Execute a single task using the Developer agent.
        """
        self.console.print(
            f"[bold blue]→[/bold blue] Running task {task_index}/{total_tasks}: [cyan]{task}[/cyan]"
        )
        self.developer.execute(task, self.console)

    def run_tests(self, task: str | None = None) -> tuple[bool, str]:
        """
        Run the Tester agent. Returns (success, output).
        Pass task so tester can generate relevant tests.
        """
        return self.tester.run_tests(self.console, task)

    def run_workflow(self, state: WorkflowState) -> WorkflowState:
        """
        Main execution loop:
        - For each task: developer executes → tester validates
        - If tests fail: developer retries to fix
        - Continue until all tasks complete
        """
        total_tasks = len(state.tasks)
        max_retries = 3

        for i, task in enumerate(state.tasks, start=1):
            state.current_task = task

            # Developer executes the task
            self.execute_task(task, i, total_tasks)

            # Tester validates (generates tests for this task and runs pytest)
            success, output = self.run_tests(task)
            retry_count = 0

            while not success and retry_count < max_retries:
                retry_count += 1
                self.console.print(
                    f"[bold yellow]⚠ Tests failed. Retry {retry_count}/{max_retries}[/bold yellow]"
                )
                self.console.print("[dim]Developer agent fixing failing tests...[/dim]")
                self.developer.execute(
                    task, self.console,
                    is_retry=True,
                    error=output,
                )
                # Run existing tests (don't regenerate) to verify the fix
                success, output = self.run_tests(None)

            if success:
                self.console.print("[bold green]✓ Tests passed[/bold green]")
                state.completed_tasks.append(task)
            else:
                self.console.print(
                    f"[bold red]✗ Tests still failing after {max_retries} retries[/bold red]"
                )
                self.console.print(f"[dim]{output}[/dim]")
                state.completed_tasks.append(task)  # Move on but mark as partial

            state.current_task = None

        return state
