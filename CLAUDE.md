# Lumii Harness

Three-agent autonomous coding harness (Initializer → Coder → Evaluator loop).
Drives Claude Code CLI via claude-code-sdk to implement features with independent verification.

## Browse tool: MUST use `chain` command

**CRITICAL: Always use `$B chain` instead of separate `$B` commands.**

The browse daemon has a parent-process watchdog that kills the server 0-15s after
the CLI process that started it exits. Each `$B` invocation is a separate short-lived
process, so the daemon dies between Bash tool calls — losing all state (cookies,
page, refs). See gstack/gstack#778.

```bash
export PATH="$HOME/.bun/bin:$PATH"
B=~/.claude/skills/gstack/browse/dist/browse

# CORRECT: chain keeps everything in one CLI process
$B chain 'goto "<url>" | screenshot --viewport /tmp/out.png'

# Multi-step interaction:
$B chain 'goto "<url>" | wait "[aria-label=Button]" | click "[aria-label=Button]" | screenshot /tmp/after.png'

# Authenticated pages (Lumii dashboard cookie injection):
JWT=$(cat ~/lumii-dashboard/.browse-session-jwt)
$B chain "goto http://124.221.48.52:3002/login | cookie session=$JWT | goto <target-url> | screenshot --viewport /tmp/out.png"
```

For exploratory testing (need snapshot before deciding next step),
batch each "action + observation" into one chain:
```bash
# Step 1: navigate + snapshot
$B chain "goto <url> | snapshot"
# Step 2: act on what you saw
$B chain 'click "@e5" | screenshot /tmp/result.png'
```

**WRONG — do NOT do this** (daemon dies between calls):
```bash
$B goto "<url>"        # starts daemon, then CLI exits
$B screenshot /tmp/x   # daemon already dead → restarts fresh, page lost
```

## Agents and state files

See README.md for full architecture. Key points:
- Fresh context every session — all shared knowledge must be in state files
- Feature list is append-only (`passes` field only)
- Visual verification required — code review alone is not acceptable
- Production verification — verify on deployed site, not localhost
