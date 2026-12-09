from crewai import Agent
from crewai_tools import FileReadTool

from config.agents.browser_automation_agent import (
    BROWSER_AGENT_BACKSTORY,
    BROWSER_AGENT_GOAL,
    BROWSER_AGENT_ROLE,
)
from config.base_config import BASE_DIR
from custom_tools.make_content_concise import make_content_concise
from custom_tools.prompt_user_input import prompt_user_input
from llm_providers import llm
from mcp_servers.playwright_mcp import playwright_mcp_server

# agent_mcps = [
#     playwright_mcp_server,
# ]

# browser_automation_agent = Agent(
#     role=BROWSER_AGENT_ROLE,
#     goal=BROWSER_AGENT_GOAL,
#     backstory=BROWSER_AGENT_BACKSTORY,
#     llm=llm,
#     mcps=agent_mcps,
#     tools=[
#         FileReadTool(
#             base_dir=str(
#                 BASE_DIR,
#             ),
#         ),
#         prompt_user_input,
#         make_content_concise,
#     ],
#     verbose=True,
# )


from crewai_tools import MCPServerAdapter
# from config.playwright_config import PLAYWRIGHT_MCP_OUTPUT_DIR
from mcp_servers.playwright_mcp import playwright_mcp_server_params

server_params = [
    playwright_mcp_server_params,
]


mcp_server_adapter = MCPServerAdapter(server_params)
# print(mcp_server_adapter)
# print(mcp_server_adapter.tools)

browser_automation_agent = Agent(
    role=BROWSER_AGENT_ROLE,
    goal=BROWSER_AGENT_GOAL,
    backstory=BROWSER_AGENT_BACKSTORY,
    llm=llm,
    # mcps=agent_mcps,
    tools=[
        FileReadTool(
            base_dir=str(
                BASE_DIR,
            ),
        ),
        prompt_user_input,
    ]
    + mcp_server_adapter.tools,
    verbose=True,
)
