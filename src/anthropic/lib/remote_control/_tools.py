"""Pre-built Claude tools for remote control operations.

These tools can be passed directly to the Claude API tool_runner
to give Claude the ability to manage remote hosts.
"""

from __future__ import annotations

import json
from typing import Optional

from ._ssh import RemoteHost, CommandResult, is_destructive_command


def _format_result(result: CommandResult) -> str:
    """Format a CommandResult as a string for Claude."""
    parts = [f"Host: {result.host}", f"Command: {result.command}", f"Exit code: {result.exit_code}"]
    if result.stdout.strip():
        parts.append(f"stdout:\n{result.stdout.strip()}")
    if result.stderr.strip():
        parts.append(f"stderr:\n{result.stderr.strip()}")
    return "\n".join(parts)


def rc_connect(host: str, port: int = 22) -> str:
    """Verify SSH connectivity to a remote host and show basic system information.

    Tests the SSH connection, verifies key-based authentication works,
    and returns basic system info (OS, uptime, disk usage).

    Args:
        host: The remote host to connect to, in user@hostname or hostname format.
        port: The SSH port number to connect on.

    Returns:
        Connection status and basic system information.
    """
    remote = RemoteHost(host=host, port=port)

    # First check basic connectivity
    check = remote.check_connection()
    if not check.success:
        return f"Connection FAILED to {host}:{port}\n{check.stderr.strip()}"

    # Get system info
    info = remote.get_system_info()
    return f"Connected to {host}:{port}\n\n{_format_result(info)}"


async def async_rc_connect(host: str, port: int = 22) -> str:
    """Verify SSH connectivity to a remote host and show basic system information.

    Tests the SSH connection, verifies key-based authentication works,
    and returns basic system info (OS, uptime, disk usage).

    Args:
        host: The remote host to connect to, in user@hostname or hostname format.
        port: The SSH port number to connect on.

    Returns:
        Connection status and basic system information.
    """
    remote = RemoteHost(host=host, port=port)

    check = await remote.async_check_connection()
    if not check.success:
        return f"Connection FAILED to {host}:{port}\n{check.stderr.strip()}"

    info = await remote.async_get_system_info()
    return f"Connected to {host}:{port}\n\n{_format_result(info)}"


def rc_run(host: str, command: str, port: int = 22, timeout: float = 30.0) -> str:
    """Execute a command on a remote host via SSH.

    Runs the given command on the specified host and returns the output.
    Warns about potentially destructive commands before execution.

    Args:
        host: The remote host in user@hostname or hostname format.
        command: The shell command to execute on the remote host.
        port: The SSH port number.
        timeout: Maximum seconds to wait for the command to complete.

    Returns:
        The command output including stdout, stderr, and exit code.
    """
    if is_destructive_command(command):
        return (
            f"WARNING: The command '{command}' contains a potentially destructive operation. "
            "Please confirm with the user before proceeding. "
            "If confirmed, call rc_run again with the same parameters."
        )

    remote = RemoteHost(host=host, port=port)
    result = remote.run(command, timeout=timeout)
    return _format_result(result)


async def async_rc_run(host: str, command: str, port: int = 22, timeout: float = 30.0) -> str:
    """Execute a command on a remote host via SSH.

    Runs the given command on the specified host and returns the output.
    Warns about potentially destructive commands before execution.

    Args:
        host: The remote host in user@hostname or hostname format.
        command: The shell command to execute on the remote host.
        port: The SSH port number.
        timeout: Maximum seconds to wait for the command to complete.

    Returns:
        The command output including stdout, stderr, and exit code.
    """
    if is_destructive_command(command):
        return (
            f"WARNING: The command '{command}' contains a potentially destructive operation. "
            "Please confirm with the user before proceeding. "
            "If confirmed, call rc_run again with the same parameters."
        )

    remote = RemoteHost(host=host, port=port)
    result = await remote.async_run(command, timeout=timeout)
    return _format_result(result)


def rc_system_info(host: str, port: int = 22) -> str:
    """Get detailed system information from a remote host.

    Retrieves OS version, uptime, disk usage, memory usage, and load average.

    Args:
        host: The remote host in user@hostname or hostname format.
        port: The SSH port number.

    Returns:
        Detailed system information from the remote host.
    """
    remote = RemoteHost(host=host, port=port)
    commands = [
        ("OS", "uname -a"),
        ("Uptime", "uptime"),
        ("Disk", "df -h /"),
        ("Memory", "free -h 2>/dev/null || vm_stat 2>/dev/null || echo 'N/A'"),
        ("Load", "cat /proc/loadavg 2>/dev/null || sysctl -n vm.loadavg 2>/dev/null || echo 'N/A'"),
    ]

    parts = [f"System info for {host}:", ""]
    for label, cmd in commands:
        result = remote.run(cmd, timeout=10.0)
        output = result.stdout.strip() if result.success else f"(failed: {result.stderr.strip()})"
        parts.append(f"[{label}]\n{output}\n")

    return "\n".join(parts)


async def async_rc_system_info(host: str, port: int = 22) -> str:
    """Get detailed system information from a remote host.

    Retrieves OS version, uptime, disk usage, memory usage, and load average.

    Args:
        host: The remote host in user@hostname or hostname format.
        port: The SSH port number.

    Returns:
        Detailed system information from the remote host.
    """
    remote = RemoteHost(host=host, port=port)
    commands = [
        ("OS", "uname -a"),
        ("Uptime", "uptime"),
        ("Disk", "df -h /"),
        ("Memory", "free -h 2>/dev/null || vm_stat 2>/dev/null || echo 'N/A'"),
        ("Load", "cat /proc/loadavg 2>/dev/null || sysctl -n vm.loadavg 2>/dev/null || echo 'N/A'"),
    ]

    parts = [f"System info for {host}:", ""]
    for label, cmd in commands:
        result = await remote.async_run(cmd, timeout=10.0)
        output = result.stdout.strip() if result.success else f"(failed: {result.stderr.strip()})"
        parts.append(f"[{label}]\n{output}\n")

    return "\n".join(parts)
