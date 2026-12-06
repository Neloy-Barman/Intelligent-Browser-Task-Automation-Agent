import shutil
from crewai_tools import FileReadTool, MCPServerAdapter
from crewai import Agent, Task, Crew, Process
from custom_tools.make_response_concise import make_response_concise
from custom_tools.prompt_user_input import prompt_user_input
from mcp_servers.playwright_mcp import playwright_mcp_server_params

from config.base_config import BASE_DIR
from config.agents.browser_automation_agent import (
    BROWSER_AGENT_BACKSTORY,
    BROWSER_AGENT_GOAL,
    BROWSER_AGENT_ROLE,
)
from config.playwright_config import PLAYWRIGHT_MCP_OUTPUT_DIR

from llm_providers import llm

from callbacks.crew_callbacks import cleanup_playwright_snapshots


class BrowserAutomationCrew:
    def __init__(self):

        self.server_params = [
            playwright_mcp_server_params,
        ]

        self.mcp_server_adapter = MCPServerAdapter(
            self.server_params,
        )
        self._closed = False

        self.external_tools = [
            FileReadTool(
                base_dir=BASE_DIR,
            ),
            prompt_user_input,
            make_response_concise,
        ]

        self.tools = self.mcp_server_adapter.tools + self.external_tools

        self.agent = Agent(
            role=BROWSER_AGENT_ROLE,
            goal=BROWSER_AGENT_GOAL,
            backstory=BROWSER_AGENT_BACKSTORY,
            llm=llm,
            tools=self.tools,
            verbose=True,
        )

        self.task = Task(
            description="""
Task Description: {user_task}

You have to follow the instructions and rules embedded. 
Finally prepare the answser and respond back to the user.
""",
            expected_output="""
The result requested by the user, stated clearly and in a well-formatted way.
""",
            agent=self.agent,
            verbose=True,
        )

        self.crew = Crew(
            agents=[self.agent],
            tasks=[self.task],
            process=Process.sequential,
            verbose=True,
            after_kickoff_callbacks=[
                cleanup_playwright_snapshots,
            ],
        )

    def close(self):
        """Stop the MCP server adapter."""
        if not self._closed:
            try:
                self.mcp_server_adapter.stop()
            finally:
                self._closed = True

    def run(self, user_task: str):
        result = None
        try:
            result = self.crew.kickoff(
                inputs={
                    "user_task": user_task,
                },
            )
        except Exception as e:
            print(f"An error occurred: {e}")
        finally:
            # self.mcp_server_adapter.stop()
            shutil.rmtree(
                str(
                    PLAYWRIGHT_MCP_OUTPUT_DIR,
                ),
                ignore_errors=True,
            )
            return result
