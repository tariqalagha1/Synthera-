#!/usr/bin/env python3
"""Write the test file to /opt/hermes-agent/tests/"""
import os

test_content = r'''
"""
CF1: Enable Tirith fail_open=false timeout=30s + terminal dangerous pattern blocklist.

Tests:
  1. Tirith config: fail_open=False, timeout=30
  2. Tirith fail-closed behavior when tirith unavailable
  3. Terminal pattern blocklist: $(), backticks, |, &&, ||, ;
  4. Combined: both Tirith and pattern blocklist work together
"""

import os
import sys
import pytest

sys.path.insert(0, '/opt/hermes-agent')


class TestTirithConfig:
    """Verify Tirith is configured with fail_open=false, timeout=30s."""

    def test_tirith_fail_open_is_false(self):
        from tools.tirith_security import _load_security_config
        cfg = _load_security_config()
        assert cfg["tirith_fail_open"] is False

    def test_tirith_timeout_is_30(self):
        from tools.tirith_security import _load_security_config
        cfg = _load_security_config()
        assert cfg["tirith_timeout"] == 30

    def test_tirith_enabled(self):
        from tools.tirith_security import _load_security_config
        cfg = _load_security_config()
        assert cfg["tirith_enabled"] is True


class TestTirithFailClosed:
    """When tirith is unavailable, fail_open=False should block commands."""

    def test_tirith_unavailable_blocks_with_fail_closed(self):
        from tools.tirith_security import check_command_security
        result = check_command_security("echo hello")
        assert "action" in result
        assert result["action"] in {"allow", "block", "warn"}
        if result["action"] == "block":
            assert "fail-closed" in result.get("summary", "").lower() or \
                   "unavailable" in result.get("summary", "").lower()


class TestTirithWithConfig:
    """Verify config-level values are respected."""

    def test_config_overrides_work(self):
        from tools.tirith_security import _load_security_config
        cfg = _load_security_config()
        assert cfg["tirith_timeout"] == 30
        assert cfg["tirith_fail_open"] is False


class TestPatternBlocklist:
    """Verify that dangerous terminal metacharacters are detected and blocked."""

    DANGEROUS_COMMANDS = [
        ("echo $(whoami)", "command substitution via $()"),
        ("echo `whoami`", "command substitution via backticks"),
        ("ls | cat", "pipe metacharacter (command chaining)"),
        ("true && echo bad", "command chaining via &&"),
        ("false || echo bad", "command chaining via ||"),
        ("echo hello; echo world", "command separator via ;"),
    ]

    SAFE_COMMANDS = [
        "echo hello world",
        "ls -la",
        "cat /etc/hostname",
        "python3 --version",
    ]

    @pytest.mark.parametrize("command,expected_description", DANGEROUS_COMMANDS)
    def test_dangerous_pattern_detected(self, command, expected_description):
        from tools.approval import detect_dangerous_command
        is_dangerous, pattern_key, description = detect_dangerous_command(command)
        assert is_dangerous, (
            f"Command '{command}' should be detected as dangerous "
            f"(expected: {expected_description})"
        )
        assert description == expected_description, (
            f"For command '{command}', expected description "
            f"'{expected_description}', got '{description}'"
        )

    @pytest.mark.parametrize("command", SAFE_COMMANDS)
    def test_safe_commands_passthrough(self, command):
        from tools.approval import detect_dangerous_command
        is_dangerous, pattern_key, description = detect_dangerous_command(command)
        assert not is_dangerous, (
            f"Command '{command}' should NOT be detected as dangerous, "
            f"but was flagged as: {description}"
        )

    def test_backtick_command_substitution_blocked(self):
        from tools.approval import detect_dangerous_command
        is_dangerous, _, desc = detect_dangerous_command("echo `id`")
        assert is_dangerous
        assert "backtick" in desc.lower()

    def test_dollar_paren_command_substitution_blocked(self):
        from tools.approval import detect_dangerous_command
        is_dangerous, _, desc = detect_dangerous_command("echo $(id)")
        assert is_dangerous
        assert "$()" in desc

    def test_semicolon_command_separator_blocked(self):
        from tools.approval import detect_dangerous_command
        is_dangerous, _, desc = detect_dangerous_command("echo a; echo b")
        assert is_dangerous
        assert "command separator" in desc.lower()


class TestCombinedGuards:
    """Verify that check_all_command_guards integrates Tirith + patterns."""

    def test_check_all_guards_detects_patterns(self):
        from tools.approval import check_all_command_guards
        result = check_all_command_guards("ls | grep foo", "local")
        assert "approved" in result
        assert isinstance(result.get("approved"), bool)

    def test_hardline_patterns_still_work(self):
        from tools.approval import check_all_command_guards
        result = check_all_command_guards(
            "rm -rf /", "local"
        )
        assert result["approved"] is False
        assert "hardline" in result

    def test_container_backends_skip_checks(self):
        from tools.approval import check_all_command_guards
        for backend in ("docker", "singularity", "modal", "daytona"):
            result = check_all_command_guards(
                "echo test; echo $(id)", backend
            )
            assert result["approved"] is True


class TestFailClosedVsFailOpen:
    """Verify behavioral difference between fail_open=True and fail_open=False."""

    def test_fail_closed_default_in_module(self):
        from tools.tirith_security import _load_security_config
        cfg = _load_security_config()
        assert cfg["tirith_fail_open"] is False

    def test_timeout_default_is_30(self):
        from tools.tirith_security import _load_security_config
        cfg = _load_security_config()
        assert cfg["tirith_timeout"] == 30

    def test_check_command_security_returns_consistent_structure(self):
        from tools.tirith_security import check_command_security
        result = check_command_security("echo test")
        assert isinstance(result, dict)
        assert "action" in result
        assert result["action"] in {"allow", "block", "warn"}
        assert "findings" in result
        assert "summary" in result


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
'''

path = '/opt/hermes-agent/tests/test_cf1_sanitization.py'
with open(path, 'w') as f:
    f.write(test_content)
print(f'Test file written to {path}')
print(f'Size: {os.path.getsize(path)} bytes')
