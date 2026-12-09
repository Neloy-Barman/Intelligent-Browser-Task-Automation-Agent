# Playwright MCP integration for CrewAI (standard crewai.mcp approach).
#
# CrewAI provides native MCP support via `MCPServerStdio`, which lets an Agent
# connect to an MCP server over stdio. Configuration flags are passed through
# environment variables (see build_playwright_env) so the tool-name prefix stays
# short and stable.

from crewai.mcp import MCPServerStdio
from crewai.mcp.filters import create_static_tool_filter

from config.playwright_config import (
    PLAYWRIGHT_BLOCKED_TOOLS,
    PLAYWRIGHT_BROWSER,
    PLAYWRIGHT_CODEGEN,
    PLAYWRIGHT_HEADLESS,
    PLAYWRIGHT_TIMEOUT_ACTION,
    PLAYWRIGHT_TIMEOUT_NAVIGATION,
    PLAYWRIGHT_TIMEOUT_SETTLE,
    PLAYWRIGHT_MCP_OUTPUT_DIR,
    PLAYWRIGHT_MCP_ISOLATED
)
from mcp import StdioServerParameters

# def build_playwright_args() -> list[str]:
#     args = ["-y", "@playwright/mcp@latest"]
#     if PLAYWRIGHT_BROWSER:
#         args.append(f"--browser={PLAYWRIGHT_BROWSER}")
#     if PLAYWRIGHT_HEADLESS:
#         args.append("--headless")
#     if PLAYWRIGHT_TIMEOUT_NAVIGATION is not None:
#         args.append(f"--timeout-navigation={PLAYWRIGHT_TIMEOUT_NAVIGATION}")
#     if PLAYWRIGHT_TIMEOUT_ACTION is not None:
#         args.append(f"--timeout-action={PLAYWRIGHT_TIMEOUT_ACTION}")
#     if PLAYWRIGHT_TIMEOUT_SETTLE is not None:
#         args.append(f"--timeout-settle={PLAYWRIGHT_TIMEOUT_SETTLE}")
#     if PLAYWRIGHT_CODEGEN:
#         args.append(f"--codegen={PLAYWRIGHT_CODEGEN}")
#     return args


# playwright_mcp_server = MCPServerStdio(
#     command="npx",
#     args=build_playwright_args(),
# )


def build_playwright_env() -> dict[str, str]:
    env: dict[str, str] = {}
    if PLAYWRIGHT_HEADLESS:
        env["PLAYWRIGHT_MCP_HEADLESS"] = "true"
    if PLAYWRIGHT_MCP_OUTPUT_DIR:
        env["PLAYWRIGHT_MCP_OUTPUT_DIR"] = str(PLAYWRIGHT_MCP_OUTPUT_DIR)
    if PLAYWRIGHT_BROWSER:
        env["PLAYWRIGHT_MCP_BROWSER"] = str(PLAYWRIGHT_BROWSER)
    if PLAYWRIGHT_TIMEOUT_NAVIGATION is not None:
        env["PLAYWRIGHT_MCP_TIMEOUT_NAVIGATION"] = str(PLAYWRIGHT_TIMEOUT_NAVIGATION)
    if PLAYWRIGHT_TIMEOUT_ACTION is not None:
        env["PLAYWRIGHT_MCP_TIMEOUT_ACTION"] = str(PLAYWRIGHT_TIMEOUT_ACTION)
    if PLAYWRIGHT_TIMEOUT_SETTLE is not None:
        env["PLAYWRIGHT_MCP_TIMEOUT_SETTLE"] = str(PLAYWRIGHT_TIMEOUT_SETTLE)
    if PLAYWRIGHT_CODEGEN:
        env["PLAYWRIGHT_MCP_CODEGEN"] = str(PLAYWRIGHT_CODEGEN)
    if PLAYWRIGHT_MCP_ISOLATED:
        env["PLAYWRIGHT_MCP_ISOLATED"] = "true"
    return env


playwright_mcp_server_params = StdioServerParameters(
    command="npx",
    args=["-y", "@playwright/mcp@latest"],
    env=build_playwright_env(),
)

playwright_mcp_server = MCPServerStdio(
    command=playwright_mcp_server_params.command,
    args=playwright_mcp_server_params.args,
    env=playwright_mcp_server_params.env,
)


# # playwright_mcp_server = MCPServerStdio(
# #     command="npx",
# #     args=["-y", "@playwright/mcp@latest"],  # short, stable prefix
# #     env=build_playwright_env(),
# # )
