# Lumii Harness

Three-agent autonomous coding harness. Drives Claude Code CLI via [`claude-code-sdk`](https://docs.anthropic.com/en/docs/claude-code/sdk) to implement features one at a time with independent verification.

```
Initializer → Coder → Coder → Coder → Evaluator → Coder → ...
                                         ↓ FAIL
                                    Coder redoes it
```

## How it works

The harness runs **three types of agent** in a loop, each in a fresh Claude Code session (no shared context window). State persists via files in the project directory.

### Agents

| Agent | Prompt | What it does |
|-------|--------|--------------|
| **Initializer** | `prompts/initializer_prompt.md` | Reads confirmed requirements + existing code. Generates `feature_list.json` with testable features and verification steps. Runs once at the start. |
| **Coder** | `prompts/coding_prompt.md` | Picks the next `passes: false` feature from `feature_list.json`. Implements it, deploys to production, verifies with headless browser, marks `passes: true`. One feature per session. |
| **Evaluator** | `prompts/evaluator_prompt.md` | Independently verifies features the Coder marked as passing. Adversarial: assumes corners were cut. Downgrades broken features back to `passes: false`. |

### Flow

1. If `feature_list.json` doesn't exist, run **Initializer** to generate it
2. Run **Coder** sessions (one feature each, fresh context every time)
3. Every N Coder sessions, run **Evaluator** to catch regressions
4. If Evaluator downgrades a feature, Coder redoes it next session
5. Loop until all features pass or max iterations reached

### State files (in project directory)

| File | Format | Purpose |
|------|--------|---------|
| `feature_list.json` | JSON array | Source of truth. Each feature has `passes: true/false`. Initializer creates it, Coder/Evaluator update the `passes` field only. |
| `claude-progress.txt` | Free text | Session notes for context recovery across sessions. Each agent appends what it did. |
| `reference_designs.md` | Markdown | Open source reference implementations. Initializer creates it, Coder reads it. |
| `design_doc.md` | Markdown | Copy of the design document (auto-copied from `~/.gstack/projects/`). Read-only reference for agents. |

### Key design decisions

- **Fresh context every session.** Each agent starts with zero memory. All shared knowledge must be in the state files. This prevents hallucination buildup.
- **Feature list is append-only.** Agents can only flip `passes: false → true` (Coder) or `true → false` (Evaluator). Never remove, reorder, or edit feature descriptions/steps.
- **Visual verification required.** Coder must take browser screenshots before marking pass. Code review alone is not acceptable (code exists ≠ feature works).
- **Production verification.** Features are verified on the deployed production site, not localhost dev server. Coder deploys before verifying.

## Prerequisites

- Python 3.10+
- Claude Code CLI installed and authenticated (`claude --version`)
- [`claude-code-sdk`](https://pypi.org/project/claude-code-sdk/) (`pip3 install claude-code-sdk`)
- gstack browse tool (`~/.claude/skills/gstack/browse/dist/browse`)

## Install

```bash
git clone git@github.com:aro-network/lumii-harness.git
cd lumii-harness
pip3 install -r requirements.txt
```

## Running a task

### Step 1: Prepare the prompts

The prompts in `prompts/` are task-specific. Each prompt has two parts:

- **Generic structure** (steps, verification rules, commit format) — stays the same across tasks
- **Task-specific content** (requirements, URLs, file paths, reference projects) — changes per task

To run a new task, update the task-specific sections in all three prompts:

| What to change | Where |
|----------------|-------|
| Confirmed requirements list | `initializer_prompt.md` → CONFIRMED REQUIREMENTS section |
| Code reading commands | `initializer_prompt.md` → STEP 1 |
| Reference open source projects | `coding_prompt.md` → STEP 2 |
| Production URL for verification | `coding_prompt.md` → STEP 7, `evaluator_prompt.md` → STEP 2 |
| Design doc path | `prompts.py` → `copy_design_doc_to_project()` |

### Step 2: Clear previous state (if switching tasks)

```bash
cd ~/your-project
rm -f feature_list.json claude-progress.txt reference_designs.md design_doc.md
```

### Step 3: Run

```bash
# Basic run
python3 autonomous_agent_demo.py --project-dir ~/your-project

# With limits
python3 autonomous_agent_demo.py --project-dir ~/your-project --max-iterations 30

# Evaluator more frequently (every 2 Coder sessions instead of 3)
python3 autonomous_agent_demo.py --project-dir ~/your-project --eval-every 2

# Different model
python3 autonomous_agent_demo.py --project-dir ~/your-project --model claude-sonnet-4-5-20250929

# Background
nohup python3 autonomous_agent_demo.py --project-dir ~/your-project --max-iterations 30 \
  > ~/harness-log.txt 2>&1 &
```

### Check progress

```bash
# Feature status
python3 -c "
import json
f = json.load(open('$HOME/your-project/feature_list.json'))
p = sum(1 for x in f if x['passes'])
print(f'{p}/{len(f)} passing')
for x in f:
    status = '✓' if x['passes'] else '✗'
    print(f'  {status} {x[\"id\"]}: {x[\"description\"]}')
"

# Session notes
cat ~/your-project/claude-progress.txt

# Full log
less ~/harness-log.txt
```

## Architecture

```
autonomous_agent_demo.py    Entry point, CLI args
    │
    ▼
agent.py                    Session loop (Initializer/Coder/Evaluator routing)
    │
    ├── client.py            Claude SDK client config (model, permissions, env)
    ├── prompts.py           Prompt template loading + design doc copy
    ├── progress.py          Progress tracking utilities
    └── security.py          Bash command whitelist (pre-tool-use hook)
```

### Security

Bash command whitelist in `security.py`. Only explicitly allowed commands can execute. Sensitive commands (`pkill`, `chmod`) have additional validation. See [DESIGN.md](DESIGN.md) for details.

## Tests

```bash
python3 -m pytest test_security.py -v
```

## Design decisions

See [DESIGN.md](DESIGN.md) for detailed design decisions, known issues, and the security model.
