"""Remote control helpers for SSH and remote command execution.

This module provides tools and utilities for managing remote hosts via SSH,
designed to integrate with Claude's tool-use capabilities.

Usage with tool_runner::

    from anthropic import Anthropic, beta_tool
    from anthropic.lib.remote_control import rc_connect, rc_run, rc_system_info

    client = Anthropic()
    runner = client.beta.messages.tool_runner(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        tools=[beta_tool(rc_connect), beta_tool(rc_run), beta_tool(rc_system_info)],
        messages=[{"role": "user", "content": "Check if my server user@example.com is up"}],
    )

Direct SSH usage::

    from anthropic.lib.remote_control import RemoteHost, ssh_run

    host = RemoteHost("deploy@prod.example.com")
    result = host.run("systemctl status nginx")
    print(result.stdout)

    # Or use the convenience function
    result = ssh_run("deploy@prod.example.com", "uptime")
"""

from ._ssh import (
    RemoteHost as RemoteHost,
    CommandResult as CommandResult,
    ssh_run as ssh_run,
    async_ssh_run as async_ssh_run,
    is_destructive_command as is_destructive_command,
    DESTRUCTIVE_PATTERNS as DESTRUCTIVE_PATTERNS,
)
from ._tools import (
    rc_connect as rc_connect,
    rc_run as rc_run,
    rc_system_info as rc_system_info,
    async_rc_connect as async_rc_connect,
    async_rc_run as async_rc_run,
    async_rc_system_info as async_rc_system_info,
)

__all__ = [
    # Core SSH classes
    "RemoteHost",
    "CommandResult",
    # Convenience functions
    "ssh_run",
    "async_ssh_run",
    # Safety utilities
    "is_destructive_command",
    "DESTRUCTIVE_PATTERNS",
    # Pre-built tools for Claude
    "rc_connect",
    "rc_run",
    "rc_system_info",
    "async_rc_connect",
    "async_rc_run",
    "async_rc_system_info",
]
