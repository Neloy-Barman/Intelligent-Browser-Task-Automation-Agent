from crewai import Agent
from crewai_tools import FileReadTool

from custom_tools.prompt_user_input import prompt_user_input

from config.agents.browser_automation_agent import (
    BROWSER_AGENT_BACKSTORY,
    BROWSER_AGENT_GOAL,
    BROWSER_AGENT_ROLE,
)

# from config.playwright_config import PLAYWRIGHT_MCP_OUTPUT_DIR
from config.base_config import BASE_DIR

from llm_providers import llm

from mcp_servers.playwright_mcp import playwright_mcp_server

# MCP servers available to this agent (standard crewai.mcp approach).
agent_mcps = [
    playwright_mcp_server,
]

browser_automation_agent = Agent(
    role=BROWSER_AGENT_ROLE,
    goal=BROWSER_AGENT_GOAL,
    backstory=BROWSER_AGENT_BACKSTORY,
    llm=llm,
    mcps=agent_mcps,
    tools=[
        FileReadTool(
            base_dir=str(
                BASE_DIR,
            ),
        ),
        prompt_user_input,
    ],
    verbose=True,
)
