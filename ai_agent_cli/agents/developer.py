"""
Developer Agent - Implements code for a given task.

Receives a task description, uses an LLM to generate code, and can invoke
tools (write_file, read_file, run_shell) to modify the workspace.
"""

from pathlib import Path
from typing import Union

from rich.console import Console

from ai_agent_cli.core.llm_client import BaseLLMClient
from ai_agent_cli.tools.file_tools import read_file, set_workspace_root, write_file
from ai_agent_cli.tools.shell_tools import run_shell

# Prompt template for code generation
DEVELOPER_PROMPT = """You are a software developer. Your task is to implement the following:

Task: {task}

Context:
- You are working in a workspace directory. All code should be written there.
- You have access to these tools (call them by including specific instructions):
  - write_file(path, content): Create or overwrite a file. Path is relative to workspace.
  - read_file(path): Read a file to understand existing code.
  - run_shell(command): Run a shell command (e.g., pip install, creating dirs).

{context}

Respond with a JSON object that describes your actions. Use this format:
{{
  "actions": [
    {{"tool": "write_file", "path": "app.py", "content": "..."}},
    {{"tool": "read_file", "path": "existing.py"}},
    {{"tool": "run_shell", "command": "pip install fastapi"}}
  ]
}}

Only include actions you will actually take. Paths must be relative to workspace.
Return ONLY the JSON object, no other text."""

DEVELOPER_FIX_PROMPT = """The tests failed. Fix the issues.

Previous task: {task}

Error/output from tests:
{error}

Respond with a JSON object of actions (same format as before):
{{
  "actions": [
    {{"tool": "write_file", "path": "...", "content": "..."}},
    ...
  ]
}}

Return ONLY the JSON object."""


class DeveloperAgent:
    """
    Agent that implements code for a task by generating tool invocations
    and executing them in the workspace.
    """

    def __init__(self, llm_client: BaseLLMClient, workspace_path: Union[Path, str]):
        self.llm_client = llm_client
        self.workspace_path = Path(workspace_path)

    def execute(self, task: str, console: Console, context: str = "", is_retry: bool = False, error: str = "") -> str:
        """
        Execute a development task. Called by the orchestrator.
        Sets workspace root and runs the developer logic.
        """
        set_workspace_root(self.workspace_path)
        summary = self.execute_task(task, context, is_retry, error)
        if summary:
            console.print(f"[dim]  {summary}[/dim]")
        return summary

    def execute_task(self, task: str, context: str = "", is_retry: bool = False, error: str = "") -> str:
        """
        Execute a development task by having the LLM generate and run tool calls.

        Args:
            task: The task description.
            context: Optional context (e.g., files read, previous outputs).
            is_retry: Whether this is a retry after test failure.
            error: Error message from failed tests (when is_retry).

        Returns:
            Summary of what was done (for logging/display).
        """
        if is_retry and error:
            prompt = DEVELOPER_FIX_PROMPT.format(task=task, error=error)
        else:
            prompt = DEVELOPER_PROMPT.format(task=task, context=context or "No prior context.")

        response = self.llm_client.generate(prompt)
        summary_parts = self._execute_actions(response)
        return "\n".join(summary_parts) if summary_parts else "No actions taken."

    def _execute_actions(self, response: str) -> list[str]:
        """Parse LLM response and execute tool actions. Returns summary lines."""
        import json
        import re

        summary = []
        text = response.strip()

        # Extract JSON object
        start = text.find("{")
        end = text.rfind("}") + 1
        if start < 0 or end <= start:
            return ["Could not parse developer response."]

        try:
            data = json.loads(text[start:end])
        except json.JSONDecodeError:
            return ["Invalid JSON in developer response."]

        actions = data.get("actions", [])
        if not isinstance(actions, list):
            return ["No actions in developer response."]

        for action in actions:
            if not isinstance(action, dict):
                continue
            tool = action.get("tool")
            path = action.get("path", "")
            content = action.get("content", "")
            command = action.get("command", "")

            try:
                if tool == "write_file":
                    write_file(path, content)  # path relative to workspace
                    summary.append(f"Wrote {path}")
                elif tool == "read_file":
                    read_file(path)
                    summary.append(f"Read {path}")
                elif tool == "run_shell":
                    run_shell(command, cwd=self.workspace_path)
                    summary.append(f"Ran: {command}")
            except Exception as e:
                summary.append(f"Error: {tool} - {e}")

        return summary
