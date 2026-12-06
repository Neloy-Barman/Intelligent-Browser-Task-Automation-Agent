from typing import Any


def get_agent_tool_descriptions(agent: Any) -> str:
    """Return a formatted string of all tool names and descriptions for an agent.

    Handles agents that may have no built-in tools, no MCP servers, or both.
    """
    tools = []

    # MCP tools resolved from the agent's MCP server configs
    mcps = getattr(agent, "mcps", None)
    if mcps:
        try:
            mcp_tools = agent.get_mcp_tools(mcps)
            if mcp_tools:
                tools.extend(mcp_tools)
        except Exception as error:
            # If MCP resolution fails, skip MCP tools rather than crashing
            print(f"Warning: MCP tool resolution failed: {error}")

    # Built-in / custom tools attached directly to the agent
    agent_tools = getattr(agent, "tools", None)
    if agent_tools:
        tools.extend(agent_tools)

    if not tools:
        print("No tools available for this agent.")
        return "No tools available for this agent."

    lines = []
    for tool in tools:
        description = getattr(tool, "description", "") or ""
        # Prefer the original (unprefixed) tool name when available (MCP tools)
        name = getattr(tool, "original_tool_name", None) or getattr(tool, "name", str(tool))
        short_desc = description.strip()
        line = f"{name}: {short_desc}" if short_desc else name
        print(line)
        lines.append(line)

    return "\n".join(lines)


if __name__ == "__main__":
    import sys

    sys.stdout.reconfigure(encoding="utf-8")
    sys.path.insert(0, ".")

    from agents.browser_automation_agent import browser_automation_agent

    print(get_agent_tool_descriptions(browser_automation_agent))
