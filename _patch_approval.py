#!/usr/bin/env python3
"""Add terminal dangerous pattern blocklist to DANGEROUS_PATTERNS in approval.py."""

with open('/opt/hermes-agent/tools/approval.py', 'r') as f:
    content = f.read()

new_patterns = """
    # Terminal dangerous pattern blocklist — command chaining/substitution metacharacters
    # that enable injection, pipeline attacks, and multi-command execution.
    (r'\\$\\(', "command substitution via $()"),
    (r'`', "command substitution via backticks"),
    (r'\\|(?!\\|)', "pipe metacharacter (command chaining)"),
    (r'&&', "command chaining via &&"),
    (r'\\|\\|', "command chaining via ||"),
    (r';', "command separator via ;"),
"""

# Find DANGEROUS_PATTERNS list start
idx = content.find('DANGEROUS_PATTERNS = [')
start = content.index('[', idx)

# Find the closing ']' — it's after all patterns, before the empty line then compiled section
closing_bracket_idx = content.index('\n]', start)

# Insert new patterns before the closing bracket
content = content[:closing_bracket_idx] + new_patterns + content[closing_bracket_idx:]

with open('/opt/hermes-agent/tools/approval.py', 'w') as f:
    f.write(content)
print('approval.py updated successfully')
