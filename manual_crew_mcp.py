import os
import sys

sys.path.insert(0, ".")

from crewai import Agent, Crew, Process, Task
from crewai_tools import MCPServerAdapter
from mcp import StdioServerParameters

from config.playwright_config import build_playwright_env


def main():
    params = StdioServerParameters(
        command="npx",
        args=["-y", "@playwright/mcp@latest"],
        env=build_playwright_env(),
    )

    adapter = MCPServerAdapter(server_params=params)
    try:
        adapter.start()
        tools = adapter.tools
        print(f"Available tools (manual Stdio): {[tool.name for tool in tools]}")

        manual_agent = Agent(
            role="Local Task Executor",
            goal="Execute a specific local task using a manually managed Stdio tool.",
            backstory="An AI proficient in controlling local processes via MCP.",
            tools=tools,
            verbose=True,
        )

        manual_task = Task(
            description="Open https://example.com and report the page title.",
            expected_output="The page title.",
            agent=manual_agent,
        )

        manual_crew = Crew(
            agents=[manual_agent],
            tasks=[manual_task],
            verbose=True,
            process=Process.sequential,
        )

        result = manual_crew.kickoff()
        print("\nCrew Task Result (Stdio - Manual):\n", result)
    except Exception as e:
        print(f"An error occurred during manual Stdio MCP integration: {e}")
    finally:
        if adapter and getattr(adapter, "is_connected", False):
            print("Stopping Stdio MCP server connection (manual)...")
            adapter.stop()
        elif adapter:
            print("Stdio MCP server adapter was not connected. No stop needed or start failed.")


if __name__ == "__main__":
    main()
