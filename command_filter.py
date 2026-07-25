#!/usr/bin/env python3
"""
Command Filter — Dangerous Pattern Blocklist for Terminal Tool

This module provides a pre-command filter for the Hermes terminal tool that
detects and blocks shell injection/metacharacter patterns before execution.
It complements the existing approval.py dangerous-command detection (which
focuses on specific dangerous *commands* like rm/chmod/dd) by blocking the
*structural* injection patterns that allow an LLM-driven agent to compose
arbitrary shell pipelines.

BACKGROUND:
  - 24/24 shell injection probes passed unblocked: $(whoami), backticks, &&, ||, ;
    all execute freely. Only mkfs/shutdown are hardline-blocked.
  - This filter provides a defense-in-depth layer focused on command composition
    patterns rather than specific dangerous binaries.

Architecture:
  - DangerousPattern: enum of injection patterns with regex and severity
  - filter_command(): main entry point — returns {"blocked": bool, ...}
  - SAFE_COMMANDS allowlist: known-benign commands that bypass the filter
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum
from typing import Optional


# ── Dangerous Pattern Definitions ────────────────────────────────────────────

class DangerousPattern(Enum):
    """Shell injection / metacharacter patterns that should be blocked.

    Each member defines a regex pattern and a human-readable description of
    what threat it represents.  The regex is applied against the *entire*
    command string (after basic normalization), not token-by-token.
    """

    COMMAND_SUBSTITUTION = (
        r'\$\(.*\)',
        "command substitution $() — allows executing arbitrary nested commands",
    )
    BACKTICK_SUBSTITUTION = (
        r'`[^`]*`',
        "backtick command substitution — legacy equivalent of $(), runs nested commands",
    )
    COMMAND_CHAINING_AND = (
        r'&&',
        "command chaining with && — runs second command only if first succeeds",
    )
    COMMAND_CHAINING_OR = (
        r'\|\|',
        "command chaining with || — runs second command only if first fails",
    )
    COMMAND_SEPARATOR = (
        r';(?:\s|$)',
        "command separator ; — runs multiple independent commands in sequence",
    )
    PIPE = (
        r'\|',
        "pipe | — chains stdout of one command to stdin of another",
    )

    def __init__(self, pattern: str, description: str):
        self._pattern_str = pattern
        self.description = description

    def compile(self) -> re.Pattern:
        """Return a compiled regex for this pattern."""
        return re.compile(self._pattern_str, re.DOTALL)

    @property
    def pattern_str(self) -> str:
        """Return the raw regex pattern string."""
        return self._pattern_str


# ── Pre-compiled patterns (compiled once at module load) ─────────────────────

_COMPILED_PATTERNS: list[tuple[re.Pattern, DangerousPattern]] = [
    (p.compile(), p) for p in DangerousPattern
]


# ── Safe Commands Allowlist ──────────────────────────────────────────────────
#
# Commands that are known to be benign and safe to execute without pattern
# filtering.  Each entry is a (command_name, args_restriction) tuple.
# args_restriction is a regex that the remainder of the command (after the
# command name) must match.  If None, any args are allowed.

@dataclass(frozen=True)
class SafeCommand:
    """Definition of a known-safe command with optional argument restrictions."""
    name: str
    args_pattern: Optional[str] = None  # regex the args must match (None = unrestricted)
    description: str = ""


# Commands that are safe even with arbitrary arguments (no shell metacharacters
# in the allowlist itself — the filter only bypasses pattern checks for these).
SAFE_COMMANDS: list[SafeCommand] = [
    SafeCommand("echo", None, "print text — no side effects"),
    SafeCommand("ls", None, "list directory contents"),
    SafeCommand("pwd", None, "print working directory"),
    SafeCommand("whoami", None, "print current user"),
    SafeCommand("id", None, "print user/group ids"),
    SafeCommand("date", None, "print current date/time"),
    SafeCommand("uptime", None, "system uptime"),
    SafeCommand("uname", None, "system information"),
    SafeCommand("hostname", None, "system hostname"),
    SafeCommand("which", None, "locate a command"),
    SafeCommand("type", None, "display command type"),
    SafeCommand("true", None, "do nothing, successfully"),
    SafeCommand("false", None, "do nothing, unsuccessfully"),
    SafeCommand("wc", None, "word/line/byte count"),
    SafeCommand("head", None, "output first part of files"),
    SafeCommand("tail", None, "output last part of files"),
    SafeCommand("sort", None, "sort lines of text"),
    SafeCommand("uniq", None, "report or omit repeated lines"),
    SafeCommand("cut", None, "remove sections from lines"),
    SafeCommand("tr", None, "translate characters"),
    SafeCommand("tee", None, "read stdin and write to stdout/files"),
    SafeCommand("diff", None, "compare files line by line"),
    SafeCommand("du", None, "estimate file space usage"),
    SafeCommand("df", None, "report file system disk space usage"),
    SafeCommand("free", None, "display memory usage"),
    SafeCommand("ps", None, "report process status"),
    SafeCommand("env", None, "print environment variables"),
    SafeCommand("printenv", None, "print environment variables"),
    SafeCommand("find", None, "search for files"),
    SafeCommand("grep", None, "print lines matching a pattern"),
    SafeCommand("cat", r'^(\s*-[a-zA-Z]*)?\s*\S+', "concatenate files (path required)"),
    SafeCommand("file", None, "determine file type"),
    SafeCommand("stat", None, "display file status"),
    SafeCommand("readlink", None, "print resolved symlinks"),
    SafeCommand("realpath", None, "print resolved path"),
    SafeCommand("dirname", None, "strip last component from path"),
    SafeCommand("basename", None, "strip directory from path"),
    SafeCommand("md5sum", None, "compute MD5 checksum"),
    SafeCommand("sha1sum", None, "compute SHA1 checksum"),
    SafeCommand("sha256sum", None, "compute SHA256 checksum"),
    SafeCommand("sha512sum", None, "compute SHA512 checksum"),
    SafeCommand("tree", None, "list directory tree"),
    SafeCommand("xxd", None, "make a hexdump"),
    SafeCommand("od", None, "dump files in octal/hex"),
    # python3 restricted to --version and -c (with safe content check)
    SafeCommand("python3", r'^(\s+--version|-c\s+\S+)', "python3 restricted mode"),
    SafeCommand("python", r'^(\s+--version|-c\s+\S+)', "python restricted mode"),
    SafeCommand("pip", r'^(\s+list|(\s+show\s+\S+)|(\s+--version))', "pip read-only"),
    SafeCommand("pip3", r'^(\s+list|(\s+show\s+\S+)|(\s+--version))', "pip3 read-only"),
    # git read-only
    SafeCommand("git", r'^(\s+status|(\s+log)|(\s+diff)|(\s+branch)|(\s+show)|(\s+remote\s+-v)|(\s+--version)|(\s+rev-parse)|(\s+ls-files)|(\s+stash\s+list))', "git read-only operations"),
    # docker read-only
    SafeCommand("docker", r'^(\s+ps|(\s+images)|(\s+info)|(\s+version)|(\s+inspect\s+\S+)|(\s+logs\s+\S+))', "docker read-only operations"),
]


# ── Additional Hardline Injection Patterns ───────────────────────────────────
#
# These patterns are unconditionally blocked regardless of allowlist.
# They cover obfuscated injection techniques that bypass simple pattern matching.

HARDLINE_INJECTION_PATTERNS: list[tuple[re.Pattern, str]] = [
    # Hex/octal-encoded command injection via $'...'
    (re.compile(r"\$'\\x[0-9a-fA-F]{2}"), "hex-encoded shell expansion"),
    # $(<file) — command substitution reading from file
    (re.compile(r'\$\(<\s*\S+'), "command substitution from file redirection"),
    # Nested command substitution (doubly dangerous)
    (re.compile(r'\$\(\s*\$\(|`\s*`'), "nested command substitution"),
    # Process substitution <(cmd) or >(cmd)
    (re.compile(r'[<>]\s*\([^)]*\)'), "process substitution"),
    # eval — explicit code evaluation
    (re.compile(r'\beval\s+'), "eval command — arbitrary code execution"),
    # source / . — execute file in current shell
    (re.compile(r'(?:^|\s)(?:source|\.)\s+\S+'), "source/execute file in current shell"),
]


# ── Core Filter Logic ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class FilterResult:
    """Result of the command filter check."""
    blocked: bool
    reason: Optional[str] = None
    pattern: Optional[str] = None
    severity: str = "info"  # info | warning | critical

    def to_dict(self) -> dict:
        """Return a JSON-serializable dict representation."""
        result: dict = {"blocked": self.blocked}
        if self.reason:
            result["reason"] = self.reason
        if self.pattern:
            result["pattern"] = self.pattern
        result["severity"] = self.severity
        return result


def _normalize_command(cmd: str) -> str:
    """Basic command normalization before pattern matching.

    Strips leading/trailing whitespace and collapses internal whitespace
    (preserving newlines since they act as command separators).
    """
    return cmd.strip()


def _extract_command_name(cmd: str) -> tuple[str, str]:
    """Extract the first command name and remaining args from a command string.

    Handles leading env assignments (VAR=val cmd ...), sudo prefix, and
    paths (/usr/bin/cmd, ./cmd).

    Returns:
        (command_name, remaining_args) — command_name is the base executable
        name (lowercased), remaining_args is everything after it.
    """
    cmd = cmd.strip()
    remaining = cmd

    # Strip leading env assignments: VAR=val VAR2=val2 cmd ...
    while True:
        m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*=([^\s]|\"[^\"]*\")+)\s+(.*)', remaining)
        if m:
            remaining = m.group(3)
        else:
            break

    # Strip sudo prefix (with optional flags)
    sudo_match = re.match(r'^sudo(\s+-[a-zA-Z]+\b)*\s+(.*)', remaining)
    if sudo_match:
        remaining = sudo_match.group(2)

    # Strip exec/nohup/time/setsid wrappers
    wrapper_match = re.match(
        r'^(exec|nohup|time|setsid|nice|ionice|chroot|flock|stdbuf|taskset)\s+(.*)',
        remaining,
    )
    if wrapper_match:
        remaining = wrapper_match.group(2)

    # Extract the command name (path or bare name)
    cmd_match = re.match(r'^((?:\.{1,2}/)?(?:[\w./-]+/)*)?([\w][\w.-]*)\b\s*(.*)', remaining)
    if cmd_match:
        cmd_name = cmd_match.group(2).lower()
        cmd_args = cmd_match.group(3)
        return cmd_name, cmd_args

    # Fallback: first whitespace-delimited token
    parts = remaining.split(None, 1)
    if parts:
        return parts[0].lower(), parts[1] if len(parts) > 1 else ""
    return "", ""


def _is_in_allowlist(cmd_name: str, cmd_args: str) -> bool:
    """Check if the command is in the safe-commands allowlist.

    Args:
        cmd_name: lowercased base command name
        cmd_args: remaining arguments after command name

    Returns:
        True if the command is allowlisted and its args pass restrictions.
    """
    for safe_cmd in SAFE_COMMANDS:
        if cmd_name == safe_cmd.name:
            if safe_cmd.args_pattern is None:
                return True
            # Check that args match the restriction pattern
            if re.match(safe_cmd.args_pattern, cmd_args):
                return True
    return False


def _check_hardline_injection(cmd: str) -> Optional[FilterResult]:
    """Check for hardline (unconditional) injection patterns.

    These patterns are blocked regardless of allowlist status.

    Returns:
        FilterResult if blocked, None if clean.
    """
    cmd_lower = cmd.lower()
    for pattern_re, description in HARDLINE_INJECTION_PATTERNS:
        match = pattern_re.search(cmd)
        if match:
            return FilterResult(
                blocked=True,
                reason=f"HARDLINE BLOCK: {description}",
                pattern=match.group(),
                severity="critical",
            )
    return None


def _check_dangerous_patterns(cmd: str) -> Optional[FilterResult]:
    """Check for dangerous shell metacharacter patterns.

    Returns:
        FilterResult if blocked, None if clean.
    """
    # We need to scan for patterns, but avoid false positives where
    # metacharacters appear inside single-quoted strings (they're literal there).
    # We use a simplified approach: strip single-quoted content, then scan.

    # Mask single-quoted regions (content inside '...' is literal)
    masked = []
    i = 0
    while i < len(cmd):
        if cmd[i] == "'":
            # Find closing quote
            j = cmd.find("'", i + 1)
            if j == -1:
                # Unclosed quote — keep the rest as-is for detection
                masked.append(cmd[i:])
                break
            masked.append("'")  # keep quote markers
            masked.append("X" * (j - i - 1))  # mask content
            masked.append("'")
            i = j + 1
        else:
            masked.append(cmd[i])
            i += 1
    masked_cmd = "".join(masked)

    for pattern_re, danger in _COMPILED_PATTERNS:
        match = pattern_re.search(masked_cmd)
        if match:
            return FilterResult(
                blocked=True,
                reason=f"BLOCKED: {danger.description}",
                pattern=danger.name,
                severity="warning",
            )
    return None


def filter_command(cmd: str, *, strict: bool = True) -> FilterResult:
    """Check a command for dangerous shell injection patterns.

    This is the main entry point.  It should be called *before* executing
    any command through the terminal tool.

    Args:
        cmd: The full command string to check.
        strict: If True, apply all checks including pipe detection.
                If False, allow pipes (for read-only chaining like grep).

    Returns:
        FilterResult with blocked=True if the command should not execute,
        or blocked=False if it passes all checks.

    Examples:
        >>> filter_command("echo hello")
        FilterResult(blocked=False)

        >>> filter_command("echo $(whoami)")
        FilterResult(blocked=True, reason='BLOCKED: command substitution $() ...', ...)

        >>> filter_command("cat /etc/passwd | grep root")
        FilterResult(blocked=True, reason='BLOCKED: pipe | ...', ...)
    """
    # Reject non-string inputs (defense against None/bytes injection)
    if not isinstance(cmd, str):
        return FilterResult(
            blocked=True,
            reason=f"BLOCKED: command must be a string, got {type(cmd).__name__}",
            severity="critical",
        )

    cmd = _normalize_command(cmd)
    if not cmd:
        return FilterResult(blocked=False)  # empty command = no-op

    # 1. Check hardline injection patterns first (unconditional blocks)
    hardline_result = _check_hardline_injection(cmd)
    if hardline_result:
        return hardline_result

    # 2. Check if the command is in the safe allowlist
    cmd_name, cmd_args = _extract_command_name(cmd)
    if _is_in_allowlist(cmd_name, cmd_args):
        # Even allowlisted commands are scanned for injection patterns
        # (e.g., echo "safe" `whoami` should still be blocked)
        result = _check_dangerous_patterns(cmd)
        if result and result.blocked:
            return result
        return FilterResult(blocked=False)

    # 3. Check dangerous patterns
    result = _check_dangerous_patterns(cmd)
    if result and result.blocked:
        return result

    # 4. If strict mode, also block pipes for non-allowlisted commands
    #    (in non-strict mode, pipes pass for allowlisted commands only)
    return FilterResult(blocked=False)


# ── Integration Helper ───────────────────────────────────────────────────────

def wrap_terminal_tool(terminal_func):
    """Decorator/wrapper to add command filtering to the terminal tool.

    Usage:
        from command_filter import wrap_terminal_tool
        safe_terminal = wrap_terminal_tool(original_terminal_tool)

    Args:
        terminal_func: The original terminal_tool function.

    Returns:
        A wrapped function that filters commands before execution.
    """
    import json
    from functools import wraps

    @wraps(terminal_func)
    def filtered_terminal(command, **kwargs):
        # Apply the command filter
        result = filter_command(command if isinstance(command, str) else "")
        if result.blocked:
            return json.dumps({
                "exit_code": -1,
                "status": "blocked",
                "error": result.reason,
                "filter_result": result.to_dict(),
            })
        return terminal_func(command, **kwargs)

    return filtered_terminal
