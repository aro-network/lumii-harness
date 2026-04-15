#!/usr/bin/env python3
"""
Lumii Three-Agent Harness
=========================

Runs the Initializer -> Coder -> Evaluator loop on lumii-dashboard.

Usage:
    python autonomous_agent_demo.py
    python autonomous_agent_demo.py --max-iterations 10
    python autonomous_agent_demo.py --eval-every 2
"""

import argparse
import asyncio
import os
from pathlib import Path

from agent import run_autonomous_agent


DEFAULT_MODEL = "claude-sonnet-4-5-20250929"
DEFAULT_PROJECT_DIR = Path.home() / "lumii-dashboard"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lumii Three-Agent Harness")

    parser.add_argument(
        "--project-dir",
        type=Path,
        default=DEFAULT_PROJECT_DIR,
        help=f"Project directory (default: {DEFAULT_PROJECT_DIR})",
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=None,
        help="Max iterations (default: unlimited)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=DEFAULT_MODEL,
        help=f"Model (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--eval-every",
        type=int,
        default=3,
        help="Run evaluator every N coding sessions (default: 3)",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    try:
        asyncio.run(
            run_autonomous_agent(
                project_dir=args.project_dir,
                model=args.model,
                max_iterations=args.max_iterations,
                eval_every=args.eval_every,
            )
        )
    except KeyboardInterrupt:
        print("\n\nInterrupted. Run again to continue.")
    except Exception as e:
        print(f"\nFatal: {e}")
        raise


if __name__ == "__main__":
    main()
