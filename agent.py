"""
Agent Session Logic — Three Agent Harness
==========================================

Initializer → Coder → Evaluator loop.
Initializer reads confirmed requirements and code, generates feature_list.json.
Coder implements features one at a time, marks code_complete.
Evaluator independently verifies, marks eval_pass. Failures go back to Coder.

feature_list.json uses two-phase status:
  - code_complete: Coder self-verified (implemented + deployed + browser checked)
  - eval_pass: Evaluator independently verified

Harness exits only when ALL features have code_complete=true AND eval_pass=true.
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


def count_features(project_dir: Path) -> dict:
    """Count features by status. Returns dict with total, code_complete, eval_pass, needs_coding, needs_eval."""
    feature_file = project_dir / "feature_list.json"
    if not feature_file.exists():
        return {"total": 0, "code_complete": 0, "eval_pass": 0, "needs_coding": 0, "needs_eval": 0}
    try:
        features = json.loads(feature_file.read_text())
        total = len(features)
        code_complete = sum(1 for f in features if f.get("code_complete"))
        eval_pass = sum(1 for f in features if f.get("eval_pass"))
        needs_coding = sum(1 for f in features if not f.get("code_complete"))
        needs_eval = sum(1 for f in features if f.get("code_complete") and not f.get("eval_pass"))
        return {"total": total, "code_complete": code_complete, "eval_pass": eval_pass,
                "needs_coding": needs_coding, "needs_eval": needs_eval}
    except Exception:
        return {"total": 0, "code_complete": 0, "eval_pass": 0, "needs_coding": 0, "needs_eval": 0}


def migrate_feature_list(project_dir: Path) -> bool:
    """Migrate old passes-based feature_list.json to code_complete/eval_pass format.
    Returns True if migration happened."""
    feature_file = project_dir / "feature_list.json"
    if not feature_file.exists():
        return False
    try:
        features = json.loads(feature_file.read_text())
        if not features or "code_complete" in features[0]:
            return False  # Already migrated or empty
        if "passes" not in features[0]:
            return False  # Unknown format

        for f in features:
            old_passes = f.pop("passes", False)
            f["code_complete"] = old_passes
            f["eval_pass"] = False  # Force evaluator to verify

        feature_file.write_text(json.dumps(features, indent=2, ensure_ascii=False))
        print(f"[migrate] Converted {len(features)} features from passes → code_complete/eval_pass")
        return True
    except Exception as e:
        print(f"[migrate] Error: {e}")
        return False


async def run_autonomous_agent(
    project_dir: Path,
    model: str,
    max_iterations: Optional[int] = None,
    eval_every: int = 3,
) -> None:
    """
    Run the three-agent loop.

    Args:
        project_dir: project directory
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

    # Migrate old format if needed
    if not is_first_run:
        migrate_feature_list(project_dir)

    # Ensure claude-progress.txt exists (avoids cat errors in prompts)
    progress_file = project_dir / "claude-progress.txt"
    if not progress_file.exists():
        progress_file.write_text("Session 0: Harness initialized. No features completed yet.\n")

    if is_first_run:
        print("No feature_list.json found — running Initializer agent first")
        copy_design_doc_to_project(project_dir)
    else:
        counts = count_features(project_dir)
        print(f"Continuing: {counts['code_complete']}/{counts['total']} code complete, "
              f"{counts['eval_pass']}/{counts['total']} eval verified")

    iteration = 0
    coding_since_eval = 0

    while True:
        iteration += 1

        if max_iterations and iteration > max_iterations:
            print(f"\nReached max iterations ({max_iterations})")
            break

        counts = count_features(project_dir)
        total = counts["total"]

        # Exit: all features code_complete AND eval_pass
        if total > 0 and counts["eval_pass"] == total:
            print(f"\n{'=' * 70}")
            print(f"  ALL {total} FEATURES COMPLETE + VERIFIED!")
            print(f"{'=' * 70}")
            break

        # Decide: Initializer, Coder, or Evaluator?
        if is_first_run:
            session_type = "initializer"
        elif counts["needs_eval"] > 0 and coding_since_eval >= eval_every:
            # Enough coding done, features waiting for eval
            session_type = "evaluator"
        elif counts["needs_eval"] > 0 and counts["needs_coding"] == 0:
            # All coding done, only eval remains
            session_type = "evaluator"
        elif counts["needs_coding"] > 0:
            session_type = "coder"
        else:
            # Shouldn't happen, but safety fallback
            session_type = "evaluator"

        print(f"\n--- Iteration {iteration} [{session_type.upper()}] ---")
        print(f"    Code complete: {counts['code_complete']}/{total}, "
              f"Eval verified: {counts['eval_pass']}/{total}, "
              f"Needs coding: {counts['needs_coding']}, "
              f"Needs eval: {counts['needs_eval']}")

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
    counts = count_features(project_dir)
    print(f"\n{'=' * 70}")
    print(f"  HARNESS COMPLETE")
    print(f"  Code complete: {counts['code_complete']}/{counts['total']}")
    print(f"  Eval verified: {counts['eval_pass']}/{counts['total']}")
    print(f"{'=' * 70}")
