"""SSH connection management and remote command execution helpers."""

from __future__ import annotations

import shlex
import asyncio
import logging
import subprocess
from dataclasses import field, dataclass
from typing import Optional

log = logging.getLogger(__name__)

# Commands considered destructive that require explicit confirmation
DESTRUCTIVE_PATTERNS = frozenset(
    [
        "rm -rf",
        "drop table",
        "drop database",
        "truncate",
        "mkfs",
        "dd if=",
        "reboot",
        "shutdown",
        "poweroff",
        "kill -9",
        "pkill -9",
        "format",
    ]
)

DEFAULT_SSH_OPTIONS = [
    "-o",
    "BatchMode=yes",
    "-o",
    "ConnectTimeout=10",
    "-o",
    "StrictHostKeyChecking=accept-new",
]


@dataclass
class CommandResult:
    """Result of a remote command execution."""

    stdout: str
    stderr: str
    exit_code: int
    host: str
    command: str

    @property
    def success(self) -> bool:
        return self.exit_code == 0

    def __str__(self) -> str:
        parts = [f"[{self.host}] Exit code: {self.exit_code}"]
        if self.stdout.strip():
            parts.append(f"stdout:\n{self.stdout.strip()}")
        if self.stderr.strip():
            parts.append(f"stderr:\n{self.stderr.strip()}")
        return "\n".join(parts)


@dataclass
class RemoteHost:
    """Represents a remote SSH host with connection parameters."""

    host: str
    """Hostname or user@host format."""

    port: int = 22
    """SSH port number."""

    ssh_options: list[str] = field(default_factory=lambda: list(DEFAULT_SSH_OPTIONS))
    """Additional SSH options passed to the ssh command."""

    def _build_ssh_cmd(self, command: str) -> list[str]:
        """Build the full SSH command list."""
        cmd = ["ssh"]
        cmd.extend(self.ssh_options)
        if self.port != 22:
            cmd.extend(["-p", str(self.port)])
        cmd.append(self.host)
        cmd.append(command)
        return cmd

    def run(self, command: str, *, timeout: float = 30.0) -> CommandResult:
        """Execute a command on the remote host synchronously.

        Args:
            command: The shell command to execute on the remote host.
            timeout: Maximum time in seconds to wait for the command to complete.

        Returns:
            A CommandResult with stdout, stderr, and exit code.

        Raises:
            subprocess.TimeoutExpired: If the command exceeds the timeout.
            FileNotFoundError: If the ssh binary is not found.
        """
        ssh_cmd = self._build_ssh_cmd(command)
        log.info("Running remote command on %s: %s", self.host, command)

        result = subprocess.run(
            ssh_cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return CommandResult(
            stdout=result.stdout,
            stderr=result.stderr,
            exit_code=result.returncode,
            host=self.host,
            command=command,
        )

    async def async_run(self, command: str, *, timeout: float = 30.0) -> CommandResult:
        """Execute a command on the remote host asynchronously.

        Args:
            command: The shell command to execute on the remote host.
            timeout: Maximum time in seconds to wait for the command to complete.

        Returns:
            A CommandResult with stdout, stderr, and exit code.

        Raises:
            asyncio.TimeoutError: If the command exceeds the timeout.
            FileNotFoundError: If the ssh binary is not found.
        """
        ssh_cmd = self._build_ssh_cmd(command)
        log.info("Running remote command on %s: %s", self.host, command)

        proc = await asyncio.create_subprocess_exec(
            *ssh_cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout_bytes, stderr_bytes = await asyncio.wait_for(
            proc.communicate(),
            timeout=timeout,
        )
        return CommandResult(
            stdout=stdout_bytes.decode("utf-8", errors="replace"),
            stderr=stderr_bytes.decode("utf-8", errors="replace"),
            exit_code=proc.returncode or 0,
            host=self.host,
            command=command,
        )

    def check_connection(self) -> CommandResult:
        """Verify SSH connectivity by running a basic command.

        Returns:
            A CommandResult from running 'echo ok' on the host.
        """
        return self.run("echo ok", timeout=15.0)

    async def async_check_connection(self) -> CommandResult:
        """Verify SSH connectivity asynchronously.

        Returns:
            A CommandResult from running 'echo ok' on the host.
        """
        return await self.async_run("echo ok", timeout=15.0)

    def get_system_info(self) -> CommandResult:
        """Get basic system information from the remote host."""
        return self.run("uname -a && uptime && df -h /", timeout=15.0)

    async def async_get_system_info(self) -> CommandResult:
        """Get basic system information from the remote host asynchronously."""
        return await self.async_run("uname -a && uptime && df -h /", timeout=15.0)


def is_destructive_command(command: str) -> bool:
    """Check if a command contains potentially destructive operations.

    Args:
        command: The command string to check.

    Returns:
        True if the command contains known destructive patterns.
    """
    lower = command.lower()
    return any(pattern in lower for pattern in DESTRUCTIVE_PATTERNS)


def ssh_run(
    host: str,
    command: str,
    *,
    port: int = 22,
    timeout: float = 30.0,
    ssh_options: Optional[list[str]] = None,
) -> CommandResult:
    """Convenience function to run a single command on a remote host.

    Args:
        host: The remote host in user@host or host format.
        command: The shell command to execute.
        port: SSH port number.
        timeout: Maximum seconds to wait.
        ssh_options: Additional SSH options.

    Returns:
        A CommandResult with the output.
    """
    remote = RemoteHost(
        host=host,
        port=port,
        ssh_options=ssh_options or list(DEFAULT_SSH_OPTIONS),
    )
    return remote.run(command, timeout=timeout)


async def async_ssh_run(
    host: str,
    command: str,
    *,
    port: int = 22,
    timeout: float = 30.0,
    ssh_options: Optional[list[str]] = None,
) -> CommandResult:
    """Async convenience function to run a single command on a remote host.

    Args:
        host: The remote host in user@host or host format.
        command: The shell command to execute.
        port: SSH port number.
        timeout: Maximum seconds to wait.
        ssh_options: Additional SSH options.

    Returns:
        A CommandResult with the output.
    """
    remote = RemoteHost(
        host=host,
        port=port,
        ssh_options=ssh_options or list(DEFAULT_SSH_OPTIONS),
    )
    return await remote.async_run(command, timeout=timeout)
