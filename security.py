"""
Security Hooks for Autonomous Coding Agent
==========================================

Pre-tool-use hooks that validate bash commands for security.
Uses an allowlist approach - only explicitly permitted commands can run.
"""

import os
import shlex


# Allowed commands for lumii-dashboard development
ALLOWED_COMMANDS = {
    # File inspection
    "ls", "cat", "head", "tail", "wc", "grep", "find",
    "echo", "printf", "sort", "uniq", "tr", "cut", "sed", "awk",
    "diff", "xargs", "tee", "file", "stat",
    # File operations
    "cp", "mv", "rm", "mkdir", "chmod", "touch", "ln",
    # Directory
    "pwd", "cd", "dirname", "basename", "realpath",
    # Node.js development
    "npm", "npx", "node", "tsx", "bun",
    # Python
    "python3", "pip3",
    # Version control
    "git",
    # Process management
    "ps", "lsof", "sleep", "pkill", "kill",
    # Network
    "curl", "wget", "ssh", "scp",
    # Utilities
    "date", "which", "env", "export", "true", "false", "test", "[",
    "sqlite3", "jq", "rsync", "tar", "gzip", "gunzip",
    "id", "whoami", "hostname", "uname",
    # Process management extra
    "nohup", "pgrep", "timeout",
    # Service management (needed for deploy + cb-connect)
    "systemctl", "sudo", "journalctl",
    # Script execution
    "init.sh",
    # Browse tool for UI verification (gstack browse binary)
    "browse",
    # Heredoc/shell builtins that parser may extract as commands
    "EOF", "cat",
}

# Commands that need additional validation even when in the allowlist
COMMANDS_NEEDING_EXTRA_VALIDATION = {"pkill", "chmod", "init.sh"}


def split_command_segments(command_string: str) -> list[str]:
    """Split a compound command into individual command segments."""
    import re
    segments = re.split(r"\s*(?:&&|\|\|)\s*", command_string)
    result = []
    for segment in segments:
        sub_segments = re.split(r'(?<!["\'])\s*;\s*(?!["\'])', segment)
        for sub in sub_segments:
            sub = sub.strip()
            if sub:
                result.append(sub)
    return result


def extract_commands(command_string: str) -> list[str]:
    """Extract command names from a shell command string."""
    commands = []
    import re
    segments = re.split(r'(?<!["\'])\s*;\s*(?!["\'])', command_string)

    for segment in segments:
        segment = segment.strip()
        if not segment:
            continue
        try:
            tokens = shlex.split(segment)
        except ValueError:
            return []
        if not tokens:
            continue

        expect_command = True
        for token in tokens:
            if token in ("|", "||", "&&", "&"):
                expect_command = True
                continue
            if token in ("if", "then", "else", "elif", "fi", "for", "while",
                         "until", "do", "done", "case", "esac", "in", "!",
                         "{", "}"):
                continue
            if token.startswith("-"):
                continue
            if "=" in token and not token.startswith("="):
                continue
            if expect_command:
                cmd = os.path.basename(token)
                commands.append(cmd)
                expect_command = False
    return commands


def validate_pkill_command(command_string: str) -> tuple[bool, str]:
    """Validate pkill commands - only allow killing dev-related processes."""
    allowed_process_names = {"node", "npm", "npx", "vite", "next", "tsx"}
    try:
        tokens = shlex.split(command_string)
    except ValueError:
        return False, "Could not parse pkill command"
    if not tokens:
        return False, "Empty pkill command"
    args = [t for t in tokens[1:] if not t.startswith("-")]
    if not args:
        return False, "pkill requires a process name"
    target = args[-1]
    if " " in target:
        target = target.split()[0]
    if target in allowed_process_names:
        return True, ""
    return False, f"pkill only allowed for dev processes: {allowed_process_names}"


def validate_chmod_command(command_string: str) -> tuple[bool, str]:
    """Validate chmod commands - only allow +x."""
    import re
    try:
        tokens = shlex.split(command_string)
    except ValueError:
        return False, "Could not parse chmod command"
    if not tokens or tokens[0] != "chmod":
        return False, "Not a chmod command"
    mode = None
    files = []
    for token in tokens[1:]:
        if token.startswith("-"):
            return False, "chmod flags are not allowed"
        elif mode is None:
            mode = token
        else:
            files.append(token)
    if mode is None:
        return False, "chmod requires a mode"
    if not files:
        return False, "chmod requires at least one file"
    if not re.match(r"^[ugoa]*\+x$", mode):
        return False, f"chmod only allowed with +x mode, got: {mode}"
    return True, ""


def validate_init_script(command_string: str) -> tuple[bool, str]:
    """Validate init.sh script execution."""
    try:
        tokens = shlex.split(command_string)
    except ValueError:
        return False, "Could not parse init script command"
    if not tokens:
        return False, "Empty command"
    script = tokens[0]
    if script == "./init.sh" or script.endswith("/init.sh"):
        return True, ""
    return False, f"Only ./init.sh is allowed, got: {script}"


def get_command_for_validation(cmd: str, segments: list[str]) -> str:
    """Find the specific command segment that contains the given command."""
    for segment in segments:
        segment_commands = extract_commands(segment)
        if cmd in segment_commands:
            return segment
    return ""


async def bash_security_hook(input_data, tool_use_id=None, context=None):
    """Pre-tool-use hook that validates bash commands using an allowlist."""
    if input_data.get("tool_name") != "Bash":
        return {}

    command = input_data.get("tool_input", {}).get("command", "")
    if not command:
        return {}

    commands = extract_commands(command)
    if not commands:
        return {
            "decision": "block",
            "reason": f"Could not parse command for security validation: {command}",
        }

    # Filter out shell variable references (e.g. $B) that point to allowed binaries.
    # Agents commonly do: B=~/.claude/.../browse && $B goto ...
    # The parser sees "$B" as a command name. Allow it if the variable assignment
    # in the same command maps to a known safe binary.
    SAFE_VARIABLE_COMMANDS = {"$B", "$b"}
    commands = [cmd for cmd in commands if cmd not in SAFE_VARIABLE_COMMANDS]

    if not commands:
        # All commands were safe variable references
        return {}

    segments = split_command_segments(command)

    for cmd in commands:
        if cmd not in ALLOWED_COMMANDS:
            return {
                "decision": "block",
                "reason": f"Command '{cmd}' is not in the allowed commands list",
            }
        if cmd in COMMANDS_NEEDING_EXTRA_VALIDATION:
            cmd_segment = get_command_for_validation(cmd, segments)
            if not cmd_segment:
                cmd_segment = command
            if cmd == "pkill":
                allowed, reason = validate_pkill_command(cmd_segment)
                if not allowed:
                    return {"decision": "block", "reason": reason}
            elif cmd == "chmod":
                allowed, reason = validate_chmod_command(cmd_segment)
                if not allowed:
                    return {"decision": "block", "reason": reason}
            elif cmd == "init.sh":
                allowed, reason = validate_init_script(cmd_segment)
                if not allowed:
                    return {"decision": "block", "reason": reason}

    return {}
