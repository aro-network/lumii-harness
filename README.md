# Lumii Harness

Three-agent autonomous coding harness. Drives Claude Code CLI via [`claude-code-sdk`](https://docs.anthropic.com/en/docs/claude-code/sdk) to implement features one at a time with independent verification.

```
Initializer → Coder → Coder → Coder → Evaluator → Coder → ...
                                         ↓ FAIL
                                    Coder redoes it
```

1. **Initializer** reads confirmed requirements + existing code → generates `feature_list.json`
2. **Coder** picks next `passes: false` feature → implements → verifies with browser → marks `passes: true`
3. **Evaluator** (every N Coder sessions) independently verifies → downgrades broken features to `passes: false`
4. Loop until all features pass or max iterations reached

Each iteration creates a **fresh Claude Code session** (context reset). State persists via files: `feature_list.json`, `claude-progress.txt`, git history.

## Prerequisites

- Python 3.10+
- Claude Code CLI installed and authenticated (`claude --version`)
- [`claude-code-sdk`](https://pypi.org/project/claude-code-sdk/) (`pip3 install claude-code-sdk`)

## Install

```bash
git clone git@github.com:aro-network/lumii-harness.git
cd lumii-harness
pip3 install -r requirements.txt
```

## Usage

```bash
# Run against a project directory
python3 autonomous_agent_demo.py --project-dir ~/my-project

# Limit iterations
python3 autonomous_agent_demo.py --project-dir ~/my-project --max-iterations 30

# Run evaluator more frequently
python3 autonomous_agent_demo.py --project-dir ~/my-project --eval-every 2

# Use a different model
python3 autonomous_agent_demo.py --model claude-sonnet-4-5-20250929

# Background with logging
nohup python3 autonomous_agent_demo.py --project-dir ~/my-project --max-iterations 30 \
  > ~/harness-log.txt 2>&1 &
```

### Check progress

```bash
# Feature status
python3 -c "
import json, sys
f = json.load(open('$HOME/my-project/feature_list.json'))
p = sum(1 for x in f if x['passes'])
print(f'{p}/{len(f)} passing')
"

# Session notes
cat ~/my-project/claude-progress.txt

# Full log
less ~/harness-log.txt
```

## How it works

### Prompt-driven agents

Each agent type has a prompt template in `prompts/`:

| Prompt | Agent | Purpose |
|--------|-------|---------|
| `initializer_prompt.md` | Initializer | Read requirements + code → generate `feature_list.json` |
| `coding_prompt.md` | Coder | Pick one feature → implement → browser verify → mark pass |
| `evaluator_prompt.md` | Evaluator | Adversarial independent verification of "passing" features |

### State files (in project directory)

| File | Format | Purpose |
|------|--------|---------|
| `feature_list.json` | JSON array | Source of truth. Each feature has `passes: true/false` |
| `claude-progress.txt` | Free text | Session notes for context recovery across sessions |

### Security

Bash command whitelist in `security.py` — only explicitly allowed commands can execute. Sensitive commands (`pkill`, `chmod`) have additional validation. See [DESIGN.md](DESIGN.md) for details.

## Customization

### Using with a different project

1. Write prompt templates in `prompts/` that describe your project's requirements
2. Update `prompts.py` if you change file names
3. Set `--project-dir` to your project path
4. The harness will generate `feature_list.json` in your project on first run

### Adjusting the security whitelist

Edit `ALLOWED_COMMANDS` in `security.py` to add/remove permitted bash commands.

## Architecture

```
autonomous_agent_demo.py    Entry point, CLI args
    │
    ▼
agent.py                    Session loop (Initializer/Coder/Evaluator routing)
    │
    ├── client.py            Claude SDK client config (model, permissions, env)
    ├── prompts.py           Prompt template loading
    ├── progress.py          Progress tracking utilities
    └── security.py          Bash command whitelist (pre-tool-use hook)
```

## Tests

```bash
python3 -m pytest test_security.py -v
```

## Design decisions

See [DESIGN.md](DESIGN.md) for detailed design decisions, known issues, and the security model.
