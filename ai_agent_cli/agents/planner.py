"""
Planner Agent - Analyzes user goals and generates a development task plan.

Uses an LLM to convert a natural language goal into a structured list
of concrete development tasks suitable for sequential execution.
"""

import json
import re

from ai_agent_cli.core.llm_client import BaseLLMClient

# Prompt template for task generation - easily extensible
PLANNER_PROMPT = """You are a software development planner. Given a user's goal, generate a clear, sequential list of development tasks.

Each task should be:
- Specific and actionable
- Ordered by dependency (earlier tasks enable later ones)
- Appropriately scoped (not too large, not too small)

User goal: {goal}

Return ONLY a JSON array of task strings. No other text or explanation.
Example format: ["create project structure", "implement API", "write tests"]

Tasks:"""


class PlannerAgent:
    """
    Agent that analyzes user goals and produces a structured task plan.
    Returns a list of strings representing development tasks.
    """

    def __init__(self, llm_client: BaseLLMClient):
        self.llm_client = llm_client

    def plan(self, goal: str) -> list[str]:
        """
        Generate a task plan from the user's goal.

        Args:
            goal: Natural language description of what the user wants to build.

        Returns:
            List of task strings, e.g. ["create project structure", "implement API"]
        """
        prompt = PLANNER_PROMPT.format(goal=goal)
        response = self.llm_client.generate(prompt)

        # Extract JSON from response (handle markdown code blocks)
        tasks = self._parse_tasks(response)
        return tasks

    def _parse_tasks(self, response: str) -> list[str]:
        """Parse LLM response into a list of task strings."""
        # Try to find JSON array in response
        text = response.strip()

        # Remove markdown code blocks if present
        code_match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
        if code_match:
            text = code_match.group(1).strip()

        # Find array boundaries
        start = text.find("[")
        end = text.rfind("]") + 1
        if start >= 0 and end > start:
            json_str = text[start:end]
            try:
                tasks = json.loads(json_str)
                if isinstance(tasks, list) and all(isinstance(t, str) for t in tasks):
                    return tasks
            except json.JSONDecodeError:
                pass

        # Fallback: try parsing the whole response
        try:
            tasks = json.loads(text)
            if isinstance(tasks, list):
                return [str(t) for t in tasks]
        except json.JSONDecodeError:
            pass

        # Last resort: split by newlines and clean
        return [line.strip().lstrip("- ").strip() for line in text.split("\n") if line.strip()]
