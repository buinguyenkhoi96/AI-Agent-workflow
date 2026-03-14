"""
Workflow state - holds goal, tasks, and execution progress.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class WorkflowState:
    """
    Central state for the agent pipeline.
    Orchestrator reads/writes this; agents receive relevant slices.
    """
    goal: str = ""
    tasks: list[str] = field(default_factory=list)
    completed_tasks: list[str] = field(default_factory=list)
    current_task: Optional[str] = None
    test_failures: list[str] = field(default_factory=list)
    retry_count: int = 0
    max_retries: int = 3

    def next_task(self) -> Optional[str]:
        """Get the next uncompleted task, or None if all done."""
        for t in self.tasks:
            if t not in self.completed_tasks:
                return t
        return None

    def mark_completed(self, task: str) -> None:
        """Mark a task as completed."""
        if task not in self.completed_tasks:
            self.completed_tasks.append(task)

    def remaining_tasks(self) -> list[str]:
        """List tasks not yet completed."""
        return [t for t in self.tasks if t not in self.completed_tasks]

    def is_done(self) -> bool:
        """True if all tasks are completed."""
        return len(self.completed_tasks) >= len(self.tasks) and len(self.tasks) > 0
