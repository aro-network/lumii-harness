"""
Claude SDK Client Configuration
================================

Configured for lumii-dashboard development.
Uses gstack browse for UI verification instead of Puppeteer MCP.
"""

import json
import os
from pathlib import Path

from claude_code_sdk import ClaudeCodeOptions, ClaudeSDKClient


def create_client(project_dir: Path, model: str) -> ClaudeSDKClient:
    """Create a Claude Agent SDK client for lumii-dashboard."""
    # claude-code-sdk drives the local `claude` CLI binary
    # which uses its own auth (OAuth / API key configured in Claude Code)
    # No separate ANTHROPIC_API_KEY needed.

    project_dir.mkdir(parents=True, exist_ok=True)

    return ClaudeSDKClient(
        options=ClaudeCodeOptions(
            model=model,
            system_prompt=(
                "You are an expert full-stack developer working on lumii-dashboard, "
                "a Next.js + React + Tailwind SaaS dashboard for AI coding agents. "
                "The design system is Lumii Glass Light (see DESIGN.md). "
                "Use design tokens from tokens.css, never hardcode colors or font sizes. "
                "Quality over speed. One feature at a time. "
                "Read design_doc.md and CLAUDE.md for project conventions."
            ),
            permission_mode="bypassPermissions",
            max_turns=1000,
            cwd=str(project_dir.resolve()),
            env={
                "PATH": f"{Path.home() / '.bun/bin'}:{os.environ.get('PATH', '/usr/local/bin:/usr/bin:/bin')}",
            },
        )
    )
