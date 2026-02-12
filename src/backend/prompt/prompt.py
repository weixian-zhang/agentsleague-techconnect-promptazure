"""
Utility module for loading AI prompts from markdown files.
"""

from pathlib import Path
from typing import Dict


class PromptLoader:
    """Loads AI prompts from markdown files in the prompt directory."""

    # Mapping of prompt keys to their markdown file names
    PROMPT_FILES: Dict[str, str] = {
        "fill_missing_values": "fill_missing_values.md",
        "task_planner": "task_planner.md",
        "optimize_user_prompt": "optimize_user_prompt.md",
    }


    def __init__(self):
        """Initialize the PromptLoader with the prompt directory path."""
        self.prompt_dir = Path(__file__).parent


    def load_prompt(self, key: str) -> str:
        """
        Load a prompt from a markdown file by key.

        Args:
            key: The unique identifier for the prompt (e.g., "fill_missing_values", "task_planner")

        Returns:
            The content of the markdown file as a string.

        Raises:
            ValueError: If the key is not found in the PROMPT_FILES mapping.
            FileNotFoundError: If the markdown file does not exist.
        """
        if key not in self.PROMPT_FILES:
            raise ValueError(
                f"Unknown prompt key: '{key}'. Available keys: {list(self.PROMPT_FILES.keys())}"
            )

        file_name = self.PROMPT_FILES[key]
        file_path = self.prompt_dir / file_name

        if not file_path.exists():
            raise FileNotFoundError(
                f"Prompt file not found: {file_path}"
            )

        with open(file_path, "r", encoding="utf-8") as f:
            return f.read()
