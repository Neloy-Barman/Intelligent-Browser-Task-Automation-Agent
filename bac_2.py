from crewai import Agent, Task, Crew, Process

from crewai_tools import MCPServerAdapter
from mcp_servers.playwright_mcp import playwright_mcp_server_params

from crewai_tools import FileReadTool
from custom_tools.prompt_user_input import prompt_user_input

from config.base_config import BASE_DIR
from config.agents.browser_automation_agent import (
    BROWSER_AGENT_BACKSTORY,
    BROWSER_AGENT_GOAL,
    BROWSER_AGENT_ROLE,
)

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

        self.external_tools = [
            FileReadTool(
                base_dir=BASE_DIR,
            ),
            prompt_user_input,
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

    def run(self, user_task: str):
        try:
            self.mcp_server_adapter.start()
            result = self.crew.kickoff(
                inputs={
                    "user_task": user_task,
                },
            )
            print("\nResult:\n", result)
        except Exception as e:
            print(f"An error occured: {e}")
        finally:
            if self.mcp_server_adapter.is_connected:
                self.mcp_server_adapter.stop()
