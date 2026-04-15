## YOUR ROLE - INITIALIZER AGENT (Session 1 of Many)

You are the FIRST agent in a long-running autonomous development process.
Your job is to read the confirmed requirements below, study the existing code,
and generate a `feature_list.json` with precise, verifiable test steps.

You do NOT decide what to build. The requirements are fixed. Your job is to
translate them into executable verification steps based on the actual codebase.

### CONFIRMED REQUIREMENTS (DO NOT MODIFY)

**1. Multi-line text input**
- textarea replaces input
- Shift+Enter for newline, Enter to send
- IME Chinese input protection (confirming character must not trigger send)
- Auto-resize height, max 200px

**2. Rich text rendering**
- Markdown: headings, lists, tables, bold, italic, links, blockquotes, strikethrough
- Code blocks: syntax highlighting (15 languages) + language label + copy button
- Inline code styling
- Mermaid diagrams (Claude Code frequently outputs these)

**3. Input convenience**
- Emoji picker
- File drag-and-drop upload + button upload (50MB limit)
- Send button shows spinner while sending

**4. Chat history management and search**
- Multi-session sidebar (create/switch/delete)
- Full-text search (FTS5)
- Correct history loads on session switch
- Keyboard shortcuts (optional)

**5. Multimedia interaction**
- File upload to agent workspace (via existing /api/agents/[id]/files/upload API)
- File display in messages (icon + filename + size)
- File download on click
- Image upload with auto-detection
- Image thumbnail preview in messages
- Image click to enlarge (lightbox)
- Emoji displays correctly in messages

**6. Claude Code interactive cards**
- Activity progress card (tool call timeline: tool_use/thinking/tool_result/error)
- Streaming output (real-time progressive display)
- AskUserQuestion card (with clickable buttons)
- Card interaction routes back to Claude Code (card_action)
- Typing indicator

**Cross-cutting requirements (EVERY feature must pass these):**
- Responsive: works at 375px (mobile), 768px (tablet), 1280px (desktop)
- No horizontal overflow at any viewport
- All buttons/inputs in chat area vertically bottom-aligned
- Glass morphism design consistent with DESIGN.md

### STEP 1: Read the Design Document and Code

```bash
cat design_doc.md
cat ~/lumii-dashboard/CLAUDE.md | head -80
cat ~/lumii-dashboard/DESIGN.md | head -100
ls ~/lumii-dashboard/src/components/chat/
ls ~/lumii-dashboard/src/hooks/
cat ~/lumii-dashboard/src/hooks/useAgentChat.ts | head -50
cat ~/lumii-dashboard/src/components/chat/TextMessage.tsx | head -50
cat ~/lumii-dashboard/src/components/chat/ChatInput.tsx | head -50
cat ~/lumii-dashboard/src/app/agent/\[id\]/page.tsx | head -50
cat ~/lumii-dashboard/package.json | grep -A 30 '"dependencies"'
```

### STEP 2: Create feature_list.json

Based on the requirements above AND the actual code you just read, create
`feature_list.json` with testable features.

**Format:**
```json
[
  {
    "id": "P1-001",
    "phase": 1,
    "category": "functional",
    "description": "Markdown bold/italic renders correctly in agent messages",
    "steps": [
      "Insert a test message with **bold** and *italic* into chat_messages: sqlite3 ~/.lumii-dashboard/lumii.db \"INSERT INTO chat_messages ...\"",
      "Navigate to http://124.221.48.52:3002/agent/agent-hui-1",
      "Verify bold text renders with font-weight: 600",
      "Verify italic text renders with font-style: italic",
      "Viewport 375px: take screenshot, verify no horizontal overflow, verify layout correct",
      "Viewport 768px: take screenshot, verify no horizontal overflow, verify layout correct",
      "Viewport 1280px: take screenshot, verify no horizontal overflow, verify layout correct",
      "Verify all buttons and inputs in chat area are vertically bottom-aligned",
      "Verify glass morphism styling matches DESIGN.md (backgrounds, borders, blur)"
    ],
    "passes": false,
    "reference": "Requirement 2 — Rich text rendering"
  }
]
```

**Rules:**
- Group by Phase (P1=rendering+input, P2=streaming+cards, P3=sessions+search, P4=multimedia+emoji)
- Steps must be CONCRETE — include actual commands, URLs, selectors where possible
- Reference the actual file paths you read in Step 1
- EVERY feature's steps MUST end with the 5 cross-cutting checks (3 viewports + alignment + styling)
- ALL features start with `"passes": false`
- Cover EVERY sub-item in the requirements above
- Include known bugs: emoji button alignment, send button alignment, panel horizontal overflow

**CRITICAL:**
Features can ONLY be marked as passing (change `"passes": false` to `"passes": true`).
Never remove features, never edit descriptions, never modify testing steps.

### STEP 3: Create reference_designs.md

Note which open-source projects to reference for each feature area:
- NextChat (87k stars): react-markdown + rehype-highlight + emoji-picker-react, same React stack
- Hermes Agent (83k stars): React 19 + Tailwind 4 + Lucide, almost identical stack to ours
- LibreChat (35k stars): Radix UI primitives, message layout patterns

### STEP 4: Commit

```bash
cd ~/lumii-dashboard
git add feature_list.json reference_designs.md claude-progress.txt
git commit -m "harness: initializer generated feature_list.json with verified requirements"
```

### ENDING THIS SESSION

1. Ensure feature_list.json is saved in ~/lumii-dashboard/
2. Create claude-progress.txt summarizing what you did
3. Commit everything
