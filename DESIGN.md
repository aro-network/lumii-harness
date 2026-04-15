# Lumii Three-Agent Harness — Design Document

## Overview

Autonomous coding harness based on [Anthropic's reference implementation](https://github.com/anthropics/claude-quickstarts/tree/main/autonomous-coding). Drives Claude Code CLI via `claude-code-sdk` to implement features one at a time with independent verification.

## Architecture

```
autonomous_agent_demo.py (entry point)
    │
    ▼
agent.py (session loop)
    │
    ├─ Iteration 1 [INITIALIZER]
    │   └─ Reads confirmed requirements from prompt
    │   └─ Reads existing codebase
    │   └─ Generates feature_list.json with verifiable steps
    │
    ├─ Iteration 2..N [CODER]
    │   └─ Picks next passes=false feature
    │   └─ Implements it
    │   └─ Verifies with browse tool (screenshots at 3 viewports)
    │   └─ Marks passes=true
    │   └─ Commits
    │
    └─ Every 3 Coder sessions [EVALUATOR]
        └─ Independent context (did not write the code)
        └─ Verifies passes=true features with browse tool
        └─ Downgrades to passes=false if broken
        └─ Forces Coder to redo failed features

Each iteration creates a FRESH Claude Code session (context reset).
State persists via files: feature_list.json, claude-progress.txt, git history.
```

## Key Files

| File | Purpose |
|------|---------|
| `autonomous_agent_demo.py` | Entry point, CLI args |
| `agent.py` | Session loop, Initializer/Coder/Evaluator routing |
| `client.py` | Claude SDK client config (model, permissions, env, hooks) |
| `prompts.py` | Prompt file loading |
| `security.py` | Bash command whitelist (defense in depth) |
| `prompts/initializer_prompt.md` | Requirements → feature_list.json |
| `prompts/coding_prompt.md` | Pick feature → implement → verify → mark |
| `prompts/evaluator_prompt.md` | Independent adversarial verification |

## State Files (in project directory)

| File | Format | Purpose |
|------|--------|---------|
| `feature_list.json` | JSON array | Source of truth. Each feature has passes: true/false |
| `claude-progress.txt` | Free text | Session notes for context recovery |
| `design_doc.md` | Markdown | Approved design document (copied from ~/.gstack/) |
| `reference_designs.md` | Markdown | Open-source project references for UI patterns |

## Critical Design Decisions

### 1. Requirements are FIXED, not generated

The Initializer does NOT decide what to build. The confirmed requirements are
embedded in the initializer prompt. Initializer's job is to translate requirements
into verifiable steps based on the actual code it reads.

### 2. feature_list.json is JSON, not Markdown

LLMs are less likely to sneakily modify JSON structures compared to Markdown.
The only allowed mutation is `"passes": false` → `"passes": true` (by Coder)
or `"passes": true` → `"passes": false` (by Evaluator).

### 3. Browser verification is mandatory

"Code exists" ≠ "Feature works". The Coder MUST use the browse tool to take
screenshots at 3 viewports (375px, 768px, 1280px) before marking a feature
as passing. If browse is broken, the feature stays as `passes: false`.

The Evaluator enforces this by independently verifying with browse. If the
Evaluator cannot use browse, it downgrades ALL unverified features.

### 4. Wiring verification

A common failure mode: component code exists but is not connected in the
parent page (e.g., `onFileUpload` prop defined but not passed). The Evaluator
must check both the component AND the calling code.

### 5. Context reset between sessions

Each session gets a fresh Claude Code instance. This prevents:
- Context anxiety (rushing as context fills)
- Accumulated drift from compaction
- The agent "remembering" it cut corners and building on that

## Known Issues from First Run (2026-04-14)

| Issue | Root Cause | Fix Applied |
|-------|-----------|-------------|
| Browse tool blocked | Not in security whitelist | Added `browse` to ALLOWED_COMMANDS |
| $B variable blocked | Parser treats shell vars as commands | Added $B to SAFE_VARIABLE_COMMANDS |
| export blocked | Not in whitelist | Added `export` |
| bun not in PATH | client.py didn't set env | Added PATH to ClaudeCodeOptions.env |
| echo/jq blocked | Not in whitelist | Added to ALLOWED_COMMANDS |
| Coder didn't mark passes | Prompt not strict enough | Added mandatory marking rules |
| onFileUpload not wired | Coder verified code not UI | Added wiring verification to Evaluator |
| claude-progress.txt missing | Not created at init | agent.py creates it if absent |
| EOF/heredoc blocked | Parser extracts EOF as command | Added EOF to ALLOWED_COMMANDS |
| nohup/pgrep blocked | Not in whitelist | Added to ALLOWED_COMMANDS |

## Security Model

Defense in depth via bash command whitelist in `security.py`:

1. Only explicitly listed commands can run
2. Sensitive commands (pkill, chmod) have additional validation
3. Shell variable references ($B) are allowed for known safe binaries
4. The whitelist covers: file ops, node/npm, python, git, curl, sqlite3, browse

The harness runs WITHOUT sandbox (sandbox=false) because it needs to access
the project directory, browse tool, and dev server. Security relies on the
command whitelist instead.
