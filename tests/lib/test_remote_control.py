"""Tests for the remote_control module."""

from __future__ import annotations

import subprocess
from unittest.mock import patch, MagicMock, AsyncMock

import pytest

from anthropic.lib.remote_control import (
    RemoteHost,
    CommandResult,
    ssh_run,
    async_ssh_run,
    is_destructive_command,
    DESTRUCTIVE_PATTERNS,
    rc_connect,
    rc_run,
    rc_system_info,
    async_rc_connect,
    async_rc_run,
    async_rc_system_info,
)


class TestCommandResult:
    def test_success(self) -> None:
        result = CommandResult(stdout="hello", stderr="", exit_code=0, host="test", command="echo hello")
        assert result.success is True

    def test_failure(self) -> None:
        result = CommandResult(stdout="", stderr="error", exit_code=1, host="test", command="bad")
        assert result.success is False

    def test_str_format(self) -> None:
        result = CommandResult(stdout="output", stderr="warn", exit_code=0, host="myhost", command="ls")
        text = str(result)
        assert "myhost" in text
        assert "Exit code: 0" in text
        assert "output" in text
        assert "warn" in text

    def test_str_empty_output(self) -> None:
        result = CommandResult(stdout="", stderr="", exit_code=0, host="myhost", command="true")
        text = str(result)
        assert "stdout" not in text
        assert "stderr" not in text


class TestRemoteHost:
    def test_default_ssh_options(self) -> None:
        host = RemoteHost("user@example.com")
        assert host.port == 22
        assert "BatchMode=yes" in " ".join(host.ssh_options)

    def test_custom_port(self) -> None:
        host = RemoteHost("user@example.com", port=2222)
        cmd = host._build_ssh_cmd("ls")
        assert "-p" in cmd
        assert "2222" in cmd

    def test_build_ssh_cmd(self) -> None:
        host = RemoteHost("user@example.com")
        cmd = host._build_ssh_cmd("uptime")
        assert cmd[0] == "ssh"
        assert cmd[-2] == "user@example.com"
        assert cmd[-1] == "uptime"

    @patch("subprocess.run")
    def test_run(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(stdout="Linux", stderr="", returncode=0)
        host = RemoteHost("user@example.com")
        result = host.run("uname")
        assert result.success
        assert result.stdout == "Linux"
        mock_run.assert_called_once()

    @patch("subprocess.run")
    def test_check_connection(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(stdout="ok\n", stderr="", returncode=0)
        host = RemoteHost("user@example.com")
        result = host.check_connection()
        assert result.success

    @patch("subprocess.run")
    def test_get_system_info(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(stdout="Linux 5.4\n", stderr="", returncode=0)
        host = RemoteHost("user@example.com")
        result = host.get_system_info()
        assert result.success


class TestIsDestructiveCommand:
    def test_safe_commands(self) -> None:
        assert is_destructive_command("ls -la") is False
        assert is_destructive_command("uptime") is False
        assert is_destructive_command("systemctl status nginx") is False

    def test_destructive_commands(self) -> None:
        assert is_destructive_command("rm -rf /var/data") is True
        assert is_destructive_command("DROP TABLE users") is True
        assert is_destructive_command("sudo reboot") is True
        assert is_destructive_command("shutdown -h now") is True
        assert is_destructive_command("kill -9 1234") is True

    def test_case_insensitive(self) -> None:
        assert is_destructive_command("DROP DATABASE mydb") is True
        assert is_destructive_command("drop database mydb") is True


class TestSshRun:
    @patch("subprocess.run")
    def test_ssh_run(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(stdout="hello", stderr="", returncode=0)
        result = ssh_run("user@host", "echo hello")
        assert result.success
        assert result.stdout == "hello"

    @patch("subprocess.run")
    def test_ssh_run_custom_port(self, mock_run: MagicMock) -> None:
        mock_run.return_value = MagicMock(stdout="ok", stderr="", returncode=0)
        result = ssh_run("user@host", "echo ok", port=2222)
        assert result.success
        call_args = mock_run.call_args[0][0]
        assert "-p" in call_args
        assert "2222" in call_args


class TestRcTools:
    @patch("anthropic.lib.remote_control._tools.RemoteHost")
    def test_rc_connect_success(self, mock_host_cls: MagicMock) -> None:
        mock_host = MagicMock()
        mock_host.check_connection.return_value = CommandResult(
            stdout="ok", stderr="", exit_code=0, host="user@host", command="echo ok"
        )
        mock_host.get_system_info.return_value = CommandResult(
            stdout="Linux 5.4", stderr="", exit_code=0, host="user@host", command="uname"
        )
        mock_host_cls.return_value = mock_host

        result = rc_connect("user@host")
        assert "Connected to user@host:22" in result

    @patch("anthropic.lib.remote_control._tools.RemoteHost")
    def test_rc_connect_failure(self, mock_host_cls: MagicMock) -> None:
        mock_host = MagicMock()
        mock_host.check_connection.return_value = CommandResult(
            stdout="", stderr="Connection refused", exit_code=255, host="user@host", command="echo ok"
        )
        mock_host_cls.return_value = mock_host

        result = rc_connect("user@host")
        assert "FAILED" in result

    def test_rc_run_destructive_warning(self) -> None:
        result = rc_run("user@host", "rm -rf /important")
        assert "WARNING" in result
        assert "destructive" in result

    @patch("anthropic.lib.remote_control._tools.RemoteHost")
    def test_rc_run_safe_command(self, mock_host_cls: MagicMock) -> None:
        mock_host = MagicMock()
        mock_host.run.return_value = CommandResult(
            stdout="output", stderr="", exit_code=0, host="user@host", command="uptime"
        )
        mock_host_cls.return_value = mock_host

        result = rc_run("user@host", "uptime")
        assert "output" in result


@pytest.mark.asyncio()
class TestAsyncRemoteHost:
    async def test_async_run(self) -> None:
        host = RemoteHost("user@example.com")
        with patch("asyncio.create_subprocess_exec") as mock_exec:
            mock_proc = AsyncMock()
            mock_proc.communicate.return_value = (b"hello", b"")
            mock_proc.returncode = 0
            mock_exec.return_value = mock_proc

            result = await host.async_run("echo hello")
            assert result.success
            assert result.stdout == "hello"

    async def test_async_ssh_run(self) -> None:
        with patch("asyncio.create_subprocess_exec") as mock_exec:
            mock_proc = AsyncMock()
            mock_proc.communicate.return_value = (b"ok", b"")
            mock_proc.returncode = 0
            mock_exec.return_value = mock_proc

            result = await async_ssh_run("user@host", "echo ok")
            assert result.success

    async def test_async_rc_run_destructive(self) -> None:
        result = await async_rc_run("user@host", "rm -rf /data")
        assert "WARNING" in result
