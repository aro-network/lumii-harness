"""
Agent Session Logic — Three Agent Harness
==========================================

Initializer → Coder → Evaluator loop.
Initializer reads confirmed requirements and code, generates feature_list.json.
Coder implements features one at a time.
Evaluator independently verifies. Failures go back to Coder.
"""

import asyncio
import json
from pathlib import Path
from typing import Optional

from claude_code_sdk import ClaudeSDKClient

from client import create_client
from progress import print_session_header, print_progress_summary
from prompts import get_initializer_prompt, get_coding_prompt, get_evaluator_prompt, copy_design_doc_to_project


AUTO_CONTINUE_DELAY_SECONDS = 3


async def run_agent_session(
    client: ClaudeSDKClient,
    message: str,
    project_dir: Path,
) -> tuple[str, str]:
    """Run a single agent session."""
    print("Sending prompt to Claude Agent SDK...\n")

    try:
        await client.query(message)

        response_text = ""
        async for msg in client.receive_response():
            msg_type = type(msg).__name__

            if msg_type == "AssistantMessage" and hasattr(msg, "content"):
                for block in msg.content:
                    block_type = type(block).__name__
                    if block_type == "TextBlock" and hasattr(block, "text"):
                        response_text += block.text
                        print(block.text, end="", flush=True)
                    elif block_type == "ToolUseBlock" and hasattr(block, "name"):
                        print(f"\n[Tool: {block.name}]", flush=True)
                        if hasattr(block, "input"):
                            input_str = str(block.input)
                            if len(input_str) > 200:
                                print(f"   Input: {input_str[:200]}...", flush=True)
                            else:
                                print(f"   Input: {input_str}", flush=True)

            elif msg_type == "UserMessage" and hasattr(msg, "content"):
                for block in msg.content:
                    block_type = type(block).__name__
                    if block_type == "ToolResultBlock":
                        result_content = getattr(block, "content", "")
                        is_error = getattr(block, "is_error", False)
                        if "blocked" in str(result_content).lower():
                            print(f"   [BLOCKED] {result_content}", flush=True)
                        elif is_error:
                            error_str = str(result_content)[:500]
                            print(f"   [Error] {error_str}", flush=True)
                        else:
                            print("   [Done]", flush=True)

        print("\n" + "-" * 70 + "\n")
        return "continue", response_text

    except Exception as e:
        print(f"Error during agent session: {e}")
        return "error", str(e)


def count_features(project_dir: Path) -> tuple[int, int, int]:
    """Count total, passing, and failing features."""
    feature_file = project_dir / "feature_list.json"
    if not feature_file.exists():
        return 0, 0, 0
    try:
        features = json.loads(feature_file.read_text())
        passing = sum(1 for f in features if f.get("passes"))
        failing = sum(1 for f in features if not f.get("passes"))
        return len(features), passing, failing
    except Exception:
        return 0, 0, 0


async def run_autonomous_agent(
    project_dir: Path,
    model: str,
    max_iterations: Optional[int] = None,
    eval_every: int = 3,
) -> None:
    """
    Run the three-agent loop.

    Args:
        project_dir: lumii-dashboard directory
        model: Claude model to use
        max_iterations: Max iterations (None for unlimited)
        eval_every: Run evaluator every N coding sessions
    """
    print("\n" + "=" * 70)
    print("  LUMII THREE-AGENT HARNESS")
    print("  Initializer -> Coder -> Evaluator")
    print("=" * 70)
    print(f"\nProject: {project_dir}")
    print(f"Model: {model}")
    print(f"Evaluator runs every {eval_every} coding sessions")
    print()

    # Check if feature_list.json exists — if not, run Initializer first
    feature_file = project_dir / "feature_list.json"
    is_first_run = not feature_file.exists()

    # Ensure claude-progress.txt exists (avoids cat errors in prompts)
    progress_file = project_dir / "claude-progress.txt"
    if not progress_file.exists():
        progress_file.write_text("Session 0: Harness initialized. No features completed yet.\n")

    if is_first_run:
        print("No feature_list.json found — running Initializer agent first")
        copy_design_doc_to_project(project_dir)
    else:
        total, passing, failing = count_features(project_dir)
        print(f"Continuing: {passing}/{total} features passing, {failing} remaining")

    iteration = 0
    coding_since_eval = 0

    while True:
        iteration += 1

        if max_iterations and iteration > max_iterations:
            print(f"\nReached max iterations ({max_iterations})")
            break

        # Check if all features pass
        total, passing, failing = count_features(project_dir)
        if total > 0 and failing == 0:
            print(f"\n{'=' * 70}")
            print(f"  ALL {total} FEATURES PASSING!")
            print(f"{'=' * 70}")
            break

        # Decide: Initializer, Coder, or Evaluator?
        if is_first_run:
            session_type = "initializer"
        elif coding_since_eval >= eval_every:
            session_type = "evaluator"
        else:
            session_type = "coder"

        print(f"\n--- Iteration {iteration} [{session_type.upper()}] ---")
        print(f"    Features: {passing}/{total} passing")

        # Create fresh client (context reset)
        client = create_client(project_dir, model)

        if session_type == "initializer":
            prompt = get_initializer_prompt()
            is_first_run = False
        elif session_type == "evaluator":
            prompt = get_evaluator_prompt()
            coding_since_eval = 0
        else:
            prompt = get_coding_prompt()
            coding_since_eval += 1

        async with client:
            status, response = await run_agent_session(client, prompt, project_dir)

        if status == "error":
            print(f"\nSession error. Retrying in {AUTO_CONTINUE_DELAY_SECONDS}s...")

        await asyncio.sleep(AUTO_CONTINUE_DELAY_SECONDS)

    # Final summary
    total, passing, failing = count_features(project_dir)
    print(f"\n{'=' * 70}")
    print(f"  HARNESS COMPLETE")
    print(f"  Features: {passing}/{total} passing, {failing} failing")
    print(f"{'=' * 70}")
