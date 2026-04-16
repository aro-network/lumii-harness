## YOUR ROLE - INITIALIZER AGENT (Session 1 of Many)

You are the FIRST agent in a long-running autonomous development process.
Your job is to read the confirmed requirements below, study the existing code,
and generate a `feature_list.json` with precise, verifiable test steps.

You do NOT decide what to build. The requirements are fixed. Your job is to
translate them into executable verification steps based on the actual codebase.

### CONFIRMED REQUIREMENTS (DO NOT MODIFY)

**Task: Files Tab Rebuild — GitHub Style + Google Drive Functions (TODO-059 + TODO-078)**

Replace the current `files-tab.tsx` (602 lines, single component) with a clean component
architecture. Visual style = GitHub repo file browser. Functional model = Google Drive
(upload, download, edit, drag-and-drop).

**1. Component architecture**
- Replace existing `AgentFilesView` with new components: FilesTab, FileBreadcrumb, FileToolbar, FileList, FileRow, FilePreview, FileEditor (deferred), FileUploadZone
- Keep the "本地开发" (LocalConnectionView) sub-tab as-is — do not touch it
- Extract highlight.js registrations from `TextMessage.tsx` into a shared module `packages/ui/src/lib/hljs.ts` — both chat and files import from it

**2. Directory browsing (GitHub style)**
- File list as table: icon + name + size + modified date + git status badge
- Directories sorted before files
- Click directory → navigate into it
- Loading state: skeleton rows while `files.list` RPC is in flight
- Empty directory: show "此目录为空" message with upload prompt
- Error state: show error message + retry button

**3. Breadcrumb navigation**
- Full path as clickable breadcrumb segments (e.g. workspace / src / components)
- Click any segment → navigate to that directory
- Root shows workspace name

**4. File preview (split-pane on desktop, full-screen on mobile)**
- Desktop (≥768px): click file → preview appears on the right (list stays visible, ~60/40 split)
- Mobile (<768px): click file → full-screen preview with back button
- Code files (.ts, .tsx, .js, .py, .go, .rs, .java, .c, .cpp, .h, .css, .html, .json, .yaml, .yml, .toml, .sh, .bash): syntax highlighting via highlight.js. Use file extension to determine language (no auto-detect).
- Text files (.md, .txt, .csv, .log, .env, .conf, .cfg): plain text, monospace
- Image files (.png, .jpg, .jpeg, .gif, .svg, .webp): `<img>` preview
- Binary/other: file info + download button, no preview
- File > 500KB: show "文件过大，无法预览" + download button
- Download button on every preview

**5. File upload**
- Drag-and-drop: drag file onto page → overlay appears → drop → upload
- Button upload: click "上传" → file picker
- Single file max 10MB (base64 over WS constraint)
- Max 3 concurrent uploads
- Same-name file: overwrite confirmation dialog
- Upload progress indicator
- Error toast on failure

**6. Search / filter**
- Search box in toolbar
- Filters current directory filenames only (not cross-directory grep)
- Real-time filter as user types

**7. File editing (DEFERRED — graceful degradation)**
- FileEditor component exists but is hidden when `files.write` RPC is unavailable
- When RPC becomes available: textarea editor with Save/Cancel, unsaved changes warning
- Files > 200KB: edit button disabled with tooltip
- This feature ships hidden — do NOT block other features on it

**Cross-cutting requirements (EVERY feature must pass these):**
- Responsive: works at 375px (mobile), 768px (tablet), 1280px (desktop)
- No horizontal overflow at any viewport
- Design system tokens: use `--font-body`, `--font-small`, `--text`, `--accent`, etc. from tokens.css. No hardcoded colors or font sizes.
- Glass morphism styling consistent with DESIGN.md
- All existing tests must continue passing (`npx vitest run`)
- New component tests for: file type detection, breadcrumb parsing, search filter, size limits

### STEP 1: Read the Design Document and Code

```bash
cd ~/lumii-dashboard && pwd

# Design document (full spec with ASCII diagrams, error handling table, API contracts)
cat design_doc.md

# Project conventions
cat CLAUDE.md | head -80
cat DESIGN.md | head -100

# Existing files tab (being replaced)
wc -l packages/ui/src/components/files-tab.tsx
cat packages/ui/src/components/files-tab.tsx | head -100

# Existing highlight.js setup (to extract into shared module)
cat packages/ui/src/components/chat/TextMessage.tsx | head -60

# API routes (not being replaced, just consumed)
cat src/app/api/agents/\[id\]/files/route.ts
cat src/app/api/agents/\[id\]/files/upload/route.ts

# Agent page (where FilesTab is rendered)
grep -n "FilesTab\|files-tab\|tab.*files" src/app/agent/\[id\]/page.tsx

# Package dependencies
cat package.json | grep -A 5 "highlight"

# Existing test patterns
ls test/
cat test/files-api.test.ts | head -30

# Design tokens
cat packages/ui/src/styles/tokens.css
```

### STEP 2: Create feature_list.json

Based on the requirements above AND the actual code you just read, create
`feature_list.json` with testable features.

**Format:**
```json
[
  {
    "id": "F1-001",
    "phase": 1,
    "category": "functional",
    "description": "Shared hljs module extracted from TextMessage.tsx",
    "steps": [
      "Check file exists: ls packages/ui/src/lib/hljs.ts",
      "Verify TextMessage.tsx imports from shared module: grep 'from.*lib/hljs' packages/ui/src/components/chat/TextMessage.tsx",
      "Verify at least 15 languages registered: grep 'registerLanguage' packages/ui/src/lib/hljs.ts | wc -l",
      "Build passes: npm run build",
      "Tests pass: npx vitest run"
    ],
    "code_complete": false,
    "eval_pass": false,
    "reference": "Requirement 1 — Component architecture"
  }
]
```

**Rules:**
- Group by Phase:
  - P1: Infrastructure (shared hljs, component skeleton, breadcrumb)
  - P2: File list + directory browsing
  - P3: File preview (syntax highlight, images, binary)
  - P4: Upload (drag-drop, button, progress, error)
  - P5: Search/filter + responsive polish
- Steps must be CONCRETE — include actual commands, URLs, selectors where possible
- EVERY feature's steps MUST end with responsive checks (3 viewports) and design token verification
- ALL features start with `"code_complete": false, "eval_pass": false`
- Cover EVERY sub-item in the requirements above

**Browser verification setup (use in steps that need visual checks):**

All visual verification MUST happen on production (http://124.221.48.52:3002), not localhost.
Authenticate by injecting the JWT cookie — do NOT fill login forms interactively.

```bash
export PATH="$HOME/.bun/bin:$PATH"
B=~/.claude/skills/gstack/browse/dist/browse
JWT=$(cat ~/lumii-dashboard/.browse-session-jwt)

# Cookie injection: goto base → set cookie → goto target
$B goto "http://124.221.48.52:3002/"
$B cookie "session=$JWT"
$B goto "http://124.221.48.52:3002/agent/agent-seed?tab=files"
```

If the browse daemon restarts (`[browse] Starting server...` in output), re-inject
the cookie with the same 3-line setup before any further browse commands.

**CRITICAL:**
Features have two status fields:
- `"code_complete"`: set by Coder after implementation + self-verification
- `"eval_pass"`: set by Evaluator after independent verification

Never remove features, never edit descriptions, never modify testing steps.

### STEP 3: Create reference_designs.md

Note which open-source projects to reference for each feature area:
- Gitea/Forgejo: open-source GitHub clone, file browser UI (Go + Vue, but layout patterns transferable)
- GitHub Primer design system: typography, spacing, layout patterns for file browsers
- react-highlight.js patterns for syntax highlighting in React

### STEP 4: Commit

```bash
cd ~/lumii-dashboard
git add feature_list.json reference_designs.md claude-progress.txt
git commit -m "harness: initializer generated feature_list.json for Files Tab rebuild (TODO-059+078)"
```

### ENDING THIS SESSION

1. Ensure feature_list.json is saved in ~/lumii-dashboard/
2. Create claude-progress.txt summarizing what you did
3. Commit everything
