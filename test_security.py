"""
Tests for security.py — bash command whitelist validation.

Run: python3 -m pytest test_security.py -v
  or: python3 test_security.py
"""

import asyncio
import unittest
from security import bash_security_hook, extract_commands, split_command_segments


class TestExtractCommands(unittest.TestCase):
    def test_simple(self):
        self.assertEqual(extract_commands("ls -la"), ["ls"])

    def test_pipe(self):
        self.assertEqual(extract_commands("cat file | grep foo"), ["cat", "grep"])

    def test_chain(self):
        self.assertEqual(extract_commands("cd dir && ls"), ["cd", "ls"])

    def test_semicolon(self):
        self.assertEqual(extract_commands("echo a; echo b"), ["echo", "echo"])

    def test_variable_assignment(self):
        cmds = extract_commands("B=something && $B goto url")
        self.assertIn("$B", cmds)

    def test_path_command(self):
        cmds = extract_commands("~/.claude/skills/gstack/browse/dist/browse goto url")
        self.assertEqual(cmds, ["browse"])


class TestSplitCommandSegments(unittest.TestCase):
    def test_and(self):
        self.assertEqual(split_command_segments("a && b"), ["a", "b"])

    def test_or(self):
        self.assertEqual(split_command_segments("a || b"), ["a", "b"])

    def test_semicolon(self):
        self.assertEqual(split_command_segments("a; b"), ["a", "b"])


class TestBashSecurityHook(unittest.TestCase):
    def _run(self, command):
        return asyncio.get_event_loop().run_until_complete(
            bash_security_hook({"tool_name": "Bash", "tool_input": {"command": command}})
        )

    def _allowed(self, command):
        result = self._run(command)
        self.assertEqual(result, {}, f"Expected ALLOWED but got: {result}")

    def _blocked(self, command):
        result = self._run(command)
        self.assertEqual(result.get("decision"), "block", f"Expected BLOCKED: {command}")

    # --- Allowed commands ---

    def test_ls(self):
        self._allowed("ls -la")

    def test_echo(self):
        self._allowed("echo hello")

    def test_npm(self):
        self._allowed("npm run build")

    def test_npx(self):
        self._allowed("npx tsc --noEmit")

    def test_git(self):
        self._allowed("git log --oneline -5")

    def test_curl(self):
        self._allowed("curl -s http://localhost:3002")

    def test_sqlite3(self):
        self._allowed('sqlite3 test.db "SELECT 1"')

    def test_jq(self):
        self._allowed("jq . feature_list.json")

    def test_python3(self):
        self._allowed("python3 -c 'print(1)'")

    def test_export(self):
        self._allowed("export PATH=/usr/bin")

    def test_nohup(self):
        self._allowed("nohup node server.js &")

    def test_pgrep(self):
        self._allowed("pgrep -f node")

    # --- Browse tool ---

    def test_browse_direct_path(self):
        self._allowed('~/.claude/skills/gstack/browse/dist/browse goto "http://localhost:3002/"')

    def test_browse_with_variable(self):
        self._allowed('B=~/.claude/skills/gstack/browse/dist/browse && $B screenshot /tmp/test.png')

    def test_browse_with_export(self):
        self._allowed('export PATH="$HOME/.bun/bin:$PATH" && B=~/.claude/skills/gstack/browse/dist/browse && $B goto "http://localhost:3002/"')

    def test_browse_snapshot(self):
        self._allowed('B=~/.claude/skills/gstack/browse/dist/browse && $B snapshot')

    def test_browse_fill(self):
        self._allowed('B=~/.claude/skills/gstack/browse/dist/browse && $B fill "@e5" "test"')

    def test_browse_viewport(self):
        self._allowed('B=~/.claude/skills/gstack/browse/dist/browse && $B viewport 375x812')

    def test_browse_responsive(self):
        self._allowed('B=~/.claude/skills/gstack/browse/dist/browse && $B responsive /tmp/verify')

    # --- Blocked commands ---

    def test_blocked_unknown(self):
        self._blocked("malicious_command --flag")

    # --- Sensitive command validation ---

    def test_pkill_node_allowed(self):
        self._allowed("pkill node")

    def test_pkill_tsx_allowed(self):
        self._allowed("pkill -f tsx")

    def test_pkill_random_blocked(self):
        self._blocked("pkill sshd")

    def test_chmod_plus_x_allowed(self):
        self._allowed("chmod +x init.sh")

    def test_chmod_777_blocked(self):
        self._blocked("chmod 777 file")

    # --- Edge cases ---

    def test_empty_command(self):
        result = self._run("")
        self.assertEqual(result, {})

    def test_non_bash_tool(self):
        result = asyncio.get_event_loop().run_until_complete(
            bash_security_hook({"tool_name": "Read", "tool_input": {"file_path": "/etc/passwd"}})
        )
        self.assertEqual(result, {})


if __name__ == "__main__":
    unittest.main()
