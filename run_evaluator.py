#!/usr/bin/env python3
"""Run a standalone Evaluator session against the current feature_list.json."""

import asyncio
from pathlib import Path
from agent import run_agent_session
from client import create_client
from prompts import get_evaluator_prompt

PROJECT_DIR = Path.home() / "lumii-dashboard"
MODEL = "claude-sonnet-4-5-20250929"


async def main():
    print("=" * 70)
    print("  STANDALONE EVALUATOR SESSION")
    print("=" * 70)

    client = create_client(PROJECT_DIR, MODEL)
    prompt = get_evaluator_prompt()

    async with client:
        status, response = await run_agent_session(client, prompt, PROJECT_DIR)

    print(f"\nEvaluator finished with status: {status}")


if __name__ == "__main__":
    asyncio.run(main())
