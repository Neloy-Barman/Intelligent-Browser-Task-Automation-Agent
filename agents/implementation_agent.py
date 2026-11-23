from crewai import Agent
from crewai_tools import FileReadTool

from config.agents.implementation_agent import (
    IMPLEMENTATION_AGENT_BACKSTORY,
    IMPLEMENTATION_AGENT_GOAL,
    IMPLEMENTATION_AGENT_ROLE,
)
from llm_providers import llm
from mcp_servers.playwright_mcp import playwright_mcp_server

implementation_mcps = [
    playwright_mcp_server,
]

implementation_agent = Agent(
    role=IMPLEMENTATION_AGENT_ROLE,
    goal=IMPLEMENTATION_AGENT_GOAL,
    backstory=IMPLEMENTATION_AGENT_BACKSTORY,
    llm=llm,
    mcps=implementation_mcps,
    tools=[
        FileReadTool(),
    ],
    verbose=True,
)
