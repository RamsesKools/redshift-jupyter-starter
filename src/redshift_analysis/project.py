"""Locating the project root and loading its .env from inside a notebook."""

from __future__ import annotations

from pathlib import Path

from dotenv import load_dotenv


def find_project_root(start: Path | None = None) -> Path:
    """Walk up from `start` until the directory holding pyproject.toml is found.

    Notebooks live at varying depths under notebooks/, so nothing in this project
    should hard-code a relative path to the root.
    """
    start = start or Path.cwd()
    for candidate in (start, *start.parents):
        if (candidate / "pyproject.toml").is_file():
            return candidate
    raise FileNotFoundError(f"No pyproject.toml found at or above {start}")


def load_project_env(start: Path | None = None) -> Path:
    """Load the project's .env into os.environ and return the project root.

    `override=True` so that re-running the setup cell after editing .env actually
    picks the new values up, instead of silently keeping the first ones loaded.
    """
    root = find_project_root(start)
    load_dotenv(root / ".env", override=True)
    return root
