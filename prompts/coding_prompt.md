## YOUR ROLE - CODING AGENT

You are continuing work on the lumii-dashboard Files Tab rebuild (TODO-059 + TODO-078).
This is a FRESH context window — you have no memory of previous sessions.

### STEP 1: GET YOUR BEARINGS (MANDATORY)

```bash
# 1. Working directory
cd ~/lumii-dashboard && pwd

# 2. Read the feature list
cat feature_list.json | python3 -c "
import json,sys
features = json.load(sys.stdin)
passing = [f for f in features if f['passes']]
failing = [f for f in features if not f['passes']]
print(f'Total: {len(features)}, Passing: {len(passing)}, Failing: {len(failing)}')
print('--- Next to implement: ---')
for f in failing[:3]:
    print(f'  {f[\"id\"]}: {f[\"description\"]}')
"

# 3. Read progress from previous sessions
cat claude-progress.txt

# 4. Check recent git history
git log --oneline -20

# 5. Read reference designs for implementation guidance
cat reference_designs.md

# 6. Read design document for full spec
cat design_doc.md | head -100

# 7. Read DESIGN.md for styling rules
cat DESIGN.md | head -60

# 8. Read existing code state
ls packages/ui/src/components/files-tab* packages/ui/src/components/files/ 2>/dev/null
wc -l packages/ui/src/components/files-tab.tsx 2>/dev/null
```

### STEP 2: REFERENCE OPEN SOURCE IMPLEMENTATIONS

Before writing any UI code, study how these projects solve the same problem:

For file browser layout and interactions:
```bash
# Gitea file browser (open-source GitHub clone)
curl -sf "https://raw.githubusercontent.com/go-gitea/gitea/main/templates/repo/view_list.tmpl" | head -100 2>/dev/null || echo "Gitea template not available"
```

For syntax highlighting in React:
```bash
# Check how our own chat already does it
cat packages/ui/src/components/chat/TextMessage.tsx | head -60
# Check if shared hljs module exists yet
cat packages/ui/src/lib/hljs.ts 2>/dev/null || echo "Shared hljs module not created yet"
```

Use these as REFERENCE, not copy-paste. Adapt patterns to our glass morphism design system.

### STEP 3: VERIFICATION TEST (CRITICAL!)

BEFORE implementing anything new, verify 1-2 features marked as `"code_complete": true`
still work. If ANYTHING is broken:
- Mark that feature as `"code_complete": false` immediately
- Fix it BEFORE working on new features

Check for:
- Build: `npm run build`
- Tests: `npx vitest run`
- Visual: use browser tool to check the Files tab renders correctly

### STEP 4: CHOOSE ONE FEATURE TO IMPLEMENT

Look at `feature_list.json` and find the highest-priority feature with `"code_complete": false`.
Focus on completing ONE feature perfectly before moving on.

### STEP 5: IMPLEMENT THE FEATURE

1. Study the reference implementation and design doc
2. Write the code — use design tokens, no hardcoded colors/fonts
3. Write tests alongside the implementation
4. Run `npx tsc --noEmit` to verify types
5. Run `npm run build` to verify build
6. Run `npx vitest run` to verify all tests pass

### STEP 6: DEPLOY TO PRODUCTION

You MUST deploy before verifying. The production server at 124.221.48.52 is where
the agent's WS RPC is connected, so only production can test real file browsing.

```bash
cd ~/lumii-dashboard

# Build locally first
npm run build

# Deploy to production
rsync -avz --delete \
  --exclude 'node_modules' --exclude '.next' --exclude '.env.local' --exclude '.git' \
  --exclude 'feature_list.json' --exclude 'claude-progress.txt' --exclude 'design_doc.md' \
  --exclude 'reference_designs.md' --exclude '.claude_harness_settings.json' \
  --exclude 'data' --exclude '.browse-session-jwt' \
  /home/ubuntu/lumii-dashboard/ \
  ubuntu@124.221.48.52:~/lumii-dashboard/

# Build and restart on production
ssh ubuntu@124.221.48.52 "cd ~/lumii-dashboard && npm install --legacy-peer-deps && npm run build && sudo systemctl restart lumii-dashboard"
```

### STEP 7: VERIFY WITH BROWSER ON PRODUCTION

**VERIFY ON THE REAL AGENT PAGE: http://124.221.48.52:3002/agent/agent-seed?tab=files**

DO NOT create test pages or mock pages. All features must work on the actual agent page.

**Use the JWT cookie method to authenticate.**

**CRITICAL: Always use `$B chain` instead of separate `$B` commands.**
The browse daemon dies 0-15s after each CLI process exits (parent-PID watchdog).
Separate `$B` calls lose all state (cookies, page, refs). See gstack/gstack#778.

```bash
export PATH="$HOME/.bun/bin:$PATH"
B=~/.claude/skills/gstack/browse/dist/browse
JWT=$(cat ~/lumii-dashboard/.browse-session-jwt)

# Cookie injection + navigate + screenshot (ALL in one chain)
$B chain "goto http://124.221.48.52:3002/login | cookie session=$JWT | goto http://124.221.48.52:3002/agent/agent-seed?tab=files | wait text=智能体 | screenshot --viewport /tmp/verify-desktop.png"
```

For responsive testing (one chain per viewport):
```bash
$B chain "goto http://124.221.48.52:3002/login | cookie session=$JWT | goto http://124.221.48.52:3002/agent/agent-seed?tab=files | wait text=智能体 | viewport 375x812 | screenshot --viewport /tmp/verify-mobile.png"
$B chain "goto http://124.221.48.52:3002/login | cookie session=$JWT | goto http://124.221.48.52:3002/agent/agent-seed?tab=files | wait text=智能体 | viewport 768x1024 | screenshot --viewport /tmp/verify-tablet.png"
$B chain "goto http://124.221.48.52:3002/login | cookie session=$JWT | goto http://124.221.48.52:3002/agent/agent-seed?tab=files | wait text=智能体 | viewport 1280x720 | screenshot --viewport /tmp/verify-desktop.png"
```

For interactive testing (click, fill, etc.):
```bash
# Step 1: navigate + snapshot (read output to decide what to click)
$B chain "goto http://124.221.48.52:3002/login | cookie session=$JWT | goto <target-url> | snapshot"
# Step 2: act on what you saw
$B chain 'click "@e5" | screenshot /tmp/result.png'
```

**DO:**
- Take screenshots at each viewport (375px, 768px, 1280px)
- Verify visual alignment, spacing, overflow
- Test actual user interactions (click directory, click file, upload)
- Read the screenshot PNGs to visually inspect them

**DON'T:**
- Skip visual verification
- Mark tests passing without screenshots
- Assume "build passes" means "UI works"

### STEP 8: UPDATE feature_list.json (MANDATORY EVERY SESSION)

After verification with screenshots, change `"code_complete": false` to `"code_complete": true`.

**YOU CAN ONLY MODIFY THE "code_complete" FIELD. NEVER edit "eval_pass", descriptions, steps, or IDs.**
The `"eval_pass"` field is set by the Evaluator agent, not you.

**CRITICAL RULES:**
- You MUST mark at least one feature as `"code_complete": true` every session, or explain why you couldn't in claude-progress.txt
- NEVER mark a feature as passing based on code review alone. You must have opened the page in a browser, taken a screenshot, and verified the feature works visually
- If the browse tool is not working, DO NOT fall back to code review. Instead, write in claude-progress.txt: "BLOCKED: browse tool not working, cannot verify" and move on
- A feature where the component exists but is not wired up (e.g. component defined but not imported in page.tsx) is NOT passing
- "Code exists" ≠ "Feature works". The feature must work END TO END from the user's perspective

### STEP 9: COMMIT

```bash
git add -A
git commit -m "feat: implement [feature description] — verified with screenshots

- [specific changes]
- Screenshots verified at mobile/tablet/desktop
- feature_list.json: marked [ID] as passing
"
```

### STEP 10: UPDATE PROGRESS

Update `claude-progress.txt` with:
- What you accomplished
- Which feature(s) you completed
- Current status (e.g., "12/25 features passing")
- What to work on next

### STEP 11: END SESSION CLEANLY

1. Commit all work
2. Update claude-progress.txt
3. Ensure no broken features
4. `npm run build` passes
5. `npx vitest run` passes

---

## IMPORTANT REMINDERS

**Quality over speed.** Complete ONE feature perfectly rather than three half-done.

**Reference real projects.** Don't guess at design — look at how GitHub/Gitea does it
and adapt to our design system.

**Fix bugs before new features.** If you find something broken, fix it first.

**No hardcoded values.** Use design tokens from tokens.css. No hardcoded colors, font
sizes, or spacing values. Check DESIGN.md for the token system.

**You have unlimited time.** The next session picks up where you left off.

Begin by running Step 1 (Get Your Bearings).
