"""
Prompt Loading Utilities
========================

Functions for loading prompt templates from the prompts directory.
"""

import shutil
from pathlib import Path


PROMPTS_DIR = Path(__file__).parent / "prompts"


def load_prompt(name: str) -> str:
    """Load a prompt template from the prompts directory."""
    prompt_path = PROMPTS_DIR / f"{name}.md"
    return prompt_path.read_text()


def get_initializer_prompt() -> str:
    """Load the initializer prompt."""
    return load_prompt("initializer_prompt")


def get_coding_prompt() -> str:
    """Load the coding agent prompt."""
    return load_prompt("coding_prompt")


def get_evaluator_prompt() -> str:
    """Load the evaluator agent prompt."""
    return load_prompt("evaluator_prompt")


def copy_design_doc_to_project(project_dir: Path) -> None:
    """Copy the design document into the project directory for the agent to read."""
    # Find the most recent design doc for this project
    design_dir = Path.home() / ".gstack/projects/lumii-dashboard"
    design_files = sorted(design_dir.glob("*-design-*.md"), key=lambda p: p.stat().st_mtime, reverse=True)
    design_source = design_files[0] if design_files else design_dir / "no-design-doc-found.md"
    design_dest = project_dir / "design_doc.md"
    if design_source.exists():
        shutil.copy(design_source, design_dest)
        print(f"Copied design doc to {design_dest}")
    else:
        print(f"WARNING: Design doc not found at {design_source}")
