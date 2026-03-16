"""Example: Using remote control tools with Claude.

This example shows how to give Claude the ability to connect to and
manage remote hosts via SSH using the built-in remote control tools.

Prerequisites:
    - SSH key-based authentication configured for your target hosts
    - The `ssh` binary available in your PATH

Usage:
    export ANTHROPIC_API_KEY=your-key
    python examples/remote_control.py
"""

import rich

from anthropic import Anthropic, beta_tool
from anthropic.lib.remote_control import rc_connect, rc_run, rc_system_info

client = Anthropic()


def main() -> None:
    # Wrap the pre-built functions as Claude tools
    tools = [
        beta_tool(rc_connect),
        beta_tool(rc_run),
        beta_tool(rc_system_info),
    ]

    # Ask Claude to manage a remote host
    runner = client.beta.messages.tool_runner(
        model="claude-sonnet-4-20250514",
        max_tokens=1024,
        tools=tools,
        messages=[
            {
                "role": "user",
                "content": "Check if my server deploy@staging.example.com is up and show me system info.",
            }
        ],
    )

    for message in runner:
        rich.print(message)


if __name__ == "__main__":
    main()
