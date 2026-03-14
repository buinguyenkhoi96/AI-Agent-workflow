"""
Shell tools for the Developer agent.
Commands run with cwd = workspace root.
"""

import subprocess
from pathlib import Path
from typing import Optional

from .file_tools import WORKSPACE_ROOT


def _get_cwd() -> Path:
    """Get workspace as cwd for shell commands."""
    if WORKSPACE_ROOT is not None:
        return WORKSPACE_ROOT
    return Path(__file__).resolve().parent.parent / "workspace"


def run_shell(command: str, cwd: Optional[Path | str] = None, timeout: int = 120) -> tuple[int, str, str]:
    """
    Run a shell command. Returns (returncode, stdout, stderr).
    cwd defaults to workspace root.
    """
    cwd = Path(cwd) if cwd else _get_cwd()
    cwd.mkdir(parents=True, exist_ok=True)
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return result.returncode, result.stdout or "", result.stderr or ""
    except subprocess.TimeoutExpired:
        return -1, "", "Command timed out"
    except Exception as e:
        return -1, "", str(e)
