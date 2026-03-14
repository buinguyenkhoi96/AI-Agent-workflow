"""
File tools for the Developer agent.
All paths are relative to workspace root unless absolute.
"""

import os
from pathlib import Path
from typing import Optional

# Workspace root - defaults to ai_agent_cli/workspace
WORKSPACE_ROOT: Optional[Path] = None


def set_workspace_root(path: str | Path) -> None:
    """Set the workspace root for all file operations."""
    global WORKSPACE_ROOT
    WORKSPACE_ROOT = Path(path)


def _resolve(path: str | Path) -> Path:
    """Resolve path relative to workspace, or absolute if given as absolute."""
    p = Path(path)
    if p.is_absolute():
        return p
    root = WORKSPACE_ROOT or Path(__file__).resolve().parent.parent / "workspace"
    return (root / path).resolve()


def write_file(path: str | Path, content: str) -> str:
    """
    Write content to a file. Creates parent dirs if needed.
    Path is relative to workspace.
    Returns the resolved absolute path.
    """
    resolved = _resolve(path)
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(content, encoding="utf-8")
    return str(resolved)


def read_file(path: str | Path) -> str:
    """
    Read file content. Path relative to workspace.
    Raises FileNotFoundError if file does not exist.
    """
    resolved = _resolve(path)
    return resolved.read_text(encoding="utf-8")


def file_exists(path: str | Path) -> bool:
    """Check if a file exists in workspace."""
    return _resolve(path).is_file()
