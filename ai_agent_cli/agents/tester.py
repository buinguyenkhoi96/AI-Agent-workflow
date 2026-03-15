"""
Tester Agent - Generates tests and runs pytest to validate code.

Responsible for:
1. Generating test files for the codebase
2. Running pytest
3. Returning success/failure status
"""

import json
from pathlib import Path
from typing import Optional

from rich.console import Console

from ai_agent_cli.core.llm_client import BaseLLMClient
from ai_agent_cli.tools.file_tools import set_workspace_root, write_file
from ai_agent_cli.tools.shell_tools import run_shell

# Prompt for generating tests
TESTER_PROMPT = """You are a test engineer. Generate pytest test code for the given task/context.

Task that was implemented: {task}

Workspace context (key files and structure): {context}

Create a test file that validates the implementation. Use pytest.
- Place tests in tests/ or in a test_*.py file
- Test the main functionality
- Keep tests simple but meaningful

Respond with a JSON object:
{{
  "test_file": "tests/test_app.py",
  "content": "import pytest\\n\\ndef test_something():\\n    assert True"
}}

Return ONLY the JSON object. The content must be valid Python with proper escaping."""


class TesterAgent:
    """
    Agent that generates tests and runs pytest to verify implementations.
    """

    def __init__(self, llm_client: BaseLLMClient, workspace_path: Path | str):
        self.llm_client = llm_client
        self.workspace_path = Path(workspace_path)

    def generate_and_run_tests(self, task: str, context: str = "") -> tuple[bool, str]:
        """
        Generate test file(s) and run pytest.

        Args:
            task: The task that was implemented.
            context: Optional context about the codebase.

        Returns:
            Tuple of (success: bool, output: str)
        """
        prompt = TESTER_PROMPT.format(task=task, context=context or "No context provided.")
        response = self.llm_client.generate(prompt)

        # Parse and write test file
        test_path, content = self._parse_test_response(response)
        if not test_path or not content:
            return False, "Could not parse or generate tests."

        set_workspace_root(self.workspace_path)
        full_path = self.workspace_path / test_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        write_file(test_path, content)

        # Run pytest
        return self._run_pytest()

    def run_existing_tests(self) -> tuple[bool, str]:
        """Run pytest on existing tests without generating new ones."""
        return self._run_pytest()

    def run_tests(self, console: Console, task: Optional[str] = None) -> tuple[bool, str]:
        """
        Main entry point for the orchestrator.
        Generates tests for the given task (or uses existing) and runs pytest.
        """
        set_workspace_root(self.workspace_path)
        if task:
            console.print("[dim]→ Tester generating tests...[/dim]")
            return self.generate_and_run_tests(task)
        # Just run existing tests
        return self._run_pytest()

    def _run_pytest(self) -> tuple[bool, str]:
        """Run pytest. Returns (success, output)."""
        returncode, stdout, stderr = run_shell(
            "python -m pytest -v --tb=short",
            cwd=self.workspace_path,
        )
        output = (stdout + "\n" + stderr).strip()
        return returncode == 0, output or ""

    def _parse_test_response(self, response: str) -> tuple[str | None, str | None]:
        """Extract test file path and content from LLM response."""
        text = response.strip()
        start = text.find("{")
        end = text.rfind("}") + 1
        if start < 0 or end <= start:
            return None, None

        try:
            import json
            data = json.loads(text[start:end])
            path = data.get("test_file") or data.get("path")
            content = data.get("content") or data.get("code")
            if path and content:
                return str(path), str(content)
        except Exception:
            pass
        return None, None
