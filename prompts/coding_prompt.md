## YOUR ROLE - CODING AGENT

You are continuing work on the lumii-dashboard Web Chat upgrade (TODO-058).
This is a FRESH context window - you have no memory of previous sessions.

### STEP 1: GET YOUR BEARINGS (MANDATORY)

```bash
# 1. Working directory
cd ~/lumii-dashboard && pwd

# 2. Read the design document
cat feature_list.json | head -20

# 3. Read progress from previous sessions
cat claude-progress.txt

# 4. Check recent git history
git log --oneline -20

# 5. Count remaining features
cat feature_list.json | grep '"passes": false' | wc -l

# 6. Read reference designs for implementation guidance
cat reference_designs.md
```

### STEP 2: REFERENCE OPEN SOURCE IMPLEMENTATIONS

Before writing any UI code, study how these projects solve the same problem:

For chat layout and responsive design:
```bash
# NextChat's chat component (87k stars, react-markdown + rehype-highlight)
curl -sf "https://raw.githubusercontent.com/ChatGPTNextWeb/NextChat/main/app/components/chat.tsx" | head -200
```

For message rendering:
```bash
# NextChat's markdown renderer
curl -sf "https://raw.githubusercontent.com/ChatGPTNextWeb/NextChat/main/app/components/markdown.tsx" | head -200
```

Use these as REFERENCE, not copy-paste. Adapt patterns to our glass morphism design system.

### STEP 3: VERIFICATION TEST (CRITICAL!)

BEFORE implementing anything new, verify 1-2 features marked as `"passes": true`
still work. If ANYTHING is broken:
- Mark that feature as `"passes": false` immediately
- Fix it BEFORE working on new features

Check for:
- Alignment issues (buttons, inputs not vertically aligned)
- Overflow (content sliding off screen)
- Mobile layout broken
- Console errors

### STEP 4: CHOOSE ONE FEATURE TO IMPLEMENT

Look at `feature_list.json` and find the highest-priority feature with `"passes": false`.
Focus on completing ONE feature perfectly before moving on.

### STEP 5: IMPLEMENT THE FEATURE

1. Study the reference implementation (NextChat/Hermes Agent/LibreChat)
2. Write the code
3. Run `npx tsc --noEmit` to verify types
4. Run `npm run build` to verify build
5. Run `npx vitest run` to verify tests

### STEP 6: DEPLOY TO PRODUCTION

You MUST deploy before verifying. The production server at 124.221.48.52 is where
cb-connect is connected, so only production can test real agent chat features.

```bash
cd ~/lumii-dashboard

# Build locally first
npm run build

# Deploy to production
rsync -avz --delete \
  --exclude 'node_modules' --exclude '.next' --exclude '.env.local' --exclude '.git' \
  --exclude 'feature_list.json' --exclude 'claude-progress.txt' --exclude 'design_doc.md' \
  --exclude 'reference_designs.md' --exclude '.claude_harness_settings.json' \
  /home/ubuntu/lumii-dashboard/ \
  ubuntu@124.221.48.52:~/lumii-dashboard/

# Build and restart on production
ssh ubuntu@124.221.48.52 "cd ~/lumii-dashboard && npm install --legacy-peer-deps && npm run build && sudo systemctl restart lumii-dashboard"
```

### STEP 7: VERIFY WITH BROWSER ON PRODUCTION

**VERIFY ON THE REAL AGENT PAGE ONLY: http://124.221.48.52:3002/agent/agent-hui-1**

DO NOT create test pages, mock pages, or any other verification shortcuts.
DO NOT use /test-chat or any page other than the real agent page.
All features must work on the actual agent page that customers use.

**The browse tool starts a new session each bash call. Use the cookie method to skip login:**

```bash
export PATH="$HOME/.bun/bin:$PATH"
B=~/.claude/skills/gstack/browse/dist/browse
JWT=$(cat ~/lumii-dashboard/.browse-session-jwt)

# Set cookie THEN navigate — this skips the login form
$B goto "http://124.221.48.52:3002/"
$B cookie "session=$JWT"
$B goto "http://124.221.48.52:3002/agent/agent-hui-1"
$B wait "text=对话" --timeout 8000 2>/dev/null; true
$B screenshot /tmp/verify-desktop.png
```

You can split browse across multiple bash calls. Just repeat the 3-line setup each time:
```bash
$B goto "http://124.221.48.52:3002/"
$B cookie "session=$(cat ~/lumii-dashboard/.browse-session-jwt)"
$B goto "http://124.221.48.52:3002/agent/agent-hui-1"
# ... any verification commands ...
```

For responsive testing:
```bash
$B viewport 375x812 && $B screenshot /tmp/verify-mobile.png
$B viewport 768x1024 && $B screenshot /tmp/verify-tablet.png
$B viewport 1280x720 && $B screenshot /tmp/verify-desktop.png
```

**DO:**
- Take screenshots at each viewport (375px, 768px, 1280px)
- Verify visual alignment, spacing, overflow
- Test actual user interactions (type, click, scroll)

**DON'T:**
- Skip visual verification
- Mark tests passing without screenshots
- Assume "build passes" means "UI works"

### STEP 8: UPDATE feature_list.json (MANDATORY EVERY SESSION)

After verification with screenshots, change `"passes": false` to `"passes": true`.

**YOU CAN ONLY MODIFY THE "passes" FIELD. NEVER edit descriptions, steps, or IDs.**

**CRITICAL RULES:**
- You MUST mark at least one feature as `"passes": true` every session, or explain why you couldn't in claude-progress.txt
- NEVER mark a feature as passing based on code review alone. You must have opened the page in a browser, taken a screenshot, and verified the feature works visually
- If the browse tool is not working, DO NOT fall back to code review. Instead, write in claude-progress.txt: "BLOCKED: browse tool not working, cannot verify" and move on. Do NOT mark anything as passing.
- A feature where the component exists but is not wired up (e.g. button defined in component but prop not passed in page.tsx) is NOT passing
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
- Current status (e.g., "12/45 features passing")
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

**Reference real projects.** Don't guess at design — look at how NextChat/Hermes Agent
does it and adapt to our design system.

**Fix bugs before new features.** If you find something broken, fix it first.

**You have unlimited time.** The next session picks up where you left off.

Begin by running Step 1 (Get Your Bearings).
