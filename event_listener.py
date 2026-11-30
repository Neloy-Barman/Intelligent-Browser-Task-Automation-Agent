# Run command: python event_listener.py

import os
import sys
from typing import Any, Callable, Dict, Optional

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), ".")))

from crewai import Crew, Process
from crewai.events.base_event_listener import BaseEventListener
from crewai.events.types.agent_events import (
    AgentExecutionCompletedEvent,
    AgentExecutionErrorEvent,
    AgentExecutionStartedEvent,
)

# from crewai.events.types.crew_events import (
#     CrewKickoffCompletedEvent,
#     CrewKickoffFailedEvent,
#     CrewKickoffStartedEvent,
# )
from crewai.events.types.task_events import (
    TaskCompletedEvent,
    TaskFailedEvent,
    TaskStartedEvent,
)
from crewai.events.types.tool_usage_events import (
    ToolExecutionErrorEvent,
    ToolUsageFinishedEvent,
    ToolUsageStartedEvent,
)

from agents.browser_automation_agent import browser_automation_agent
from tasks.browser_automation_task import browser_automation_task


class CustomEventListener(BaseEventListener):
    def __init__(self, on_event: Optional[Callable[[Dict[str, Any]], None]] = None):
        self.on_event = on_event
        self.results = {
            "agent": {},
            "task": {},
            "tool": {},
        }
        super().__init__()

    def _emit(self, event: Dict[str, Any], message: str) -> None:
        """Print the human-readable message and forward structured event data.

        The optional `on_event` callback receives the structured event dict so
        that consumers (e.g. the Streamlit frontend) can render rich UI cards.
        """
        print(message)
        if self.on_event:
            self.on_event(event)

    def setup_listeners(self, crewai_event_bus):
        @crewai_event_bus.on(AgentExecutionStartedEvent)
        def on_agent_execution_started(source, event):
            name = event.agent_role
            event_id = event.agent_id
            self._emit(
                {
                    "id": event_id,
                    "type": "agent",
                    "name": name,
                    "status": "running",
                    "output": None,
                    "error": None,
                },
                f"Agent '{name}' execution has started.",
            )

        @crewai_event_bus.on(AgentExecutionCompletedEvent)
        def on_agent_execution_completed(source, event):
            name = event.agent_role
            event_id = event.agent_id
            output = getattr(event, "output", None)
            output_str = str(output) if output is not None else None
            self.results["agent"][event_id] = output
            self._emit(
                {
                    "id": event_id,
                    "type": "agent",
                    "name": name,
                    "status": "completed",
                    "output": output_str,
                    "error": None,
                },
                f"Agent '{name}' execution completed successfully.",
            )

        @crewai_event_bus.on(AgentExecutionErrorEvent)
        def on_agent_execution_error(source, event):
            name = event.agent_role
            event_id = event.agent_id
            error = getattr(event, "error", None)
            self._emit(
                {
                    "id": event_id,
                    "type": "agent",
                    "name": name,
                    "status": "failed",
                    "output": None,
                    "error": str(error) if error is not None else None,
                },
                f"Agent '{name}' execution failed: {error}",
            )

        @crewai_event_bus.on(TaskStartedEvent)
        def on_task_started(source, event):
            name = getattr(event, "task_name", "")
            event_id = event.task_id
            self._emit(
                {
                    "id": event_id,
                    "type": "task",
                    "name": name,
                    "status": "running",
                    "output": None,
                    "error": None,
                },
                f"Task '{name}' execution has started.",
            )

        @crewai_event_bus.on(TaskCompletedEvent)
        def on_task_completed(source, event):
            name = getattr(event, "task_name", "")
            event_id = event.task_id
            output = getattr(event, "output", None)
            output_str = str(output) if output is not None else None
            self.results["task"][event_id] = output
            self._emit(
                {
                    "id": event_id,
                    "type": "task",
                    "name": name,
                    "status": "completed",
                    "output": output_str,
                    "error": None,
                },
                f"Task '{name}' execution completed successfully.",
            )

        @crewai_event_bus.on(TaskFailedEvent)
        def on_task_failed(source, event):
            name = getattr(event, "task_name", "")
            event_id = event.task_id
            error = getattr(event, "error", None)
            self._emit(
                {
                    "id": event_id,
                    "type": "task",
                    "name": name,
                    "status": "failed",
                    "output": None,
                    "error": str(error) if error is not None else None,
                },
                f"Task '{name}' failed: {error}",
            )

        @crewai_event_bus.on(ToolUsageStartedEvent)
        def on_tool_usage_started(source, event):
            name = event.tool_name
            event_id = f"tool:{name}"
            self._emit(
                {
                    "id": event_id,
                    "type": "tool",
                    "name": name,
                    "status": "running",
                    "output": None,
                    "error": None,
                },
                f"Tool '{name}' execution has started.",
            )

        @crewai_event_bus.on(ToolUsageFinishedEvent)
        def on_tool_usage_finished(source, event):
            name = event.tool_name
            event_id = f"tool:{name}"
            if getattr(event, "failure", False):
                error = getattr(event, "error", None)
                self._emit(
                    {
                        "id": event_id,
                        "type": "tool",
                        "name": name,
                        "status": "failed",
                        "output": None,
                        "error": str(error) if error is not None else None,
                    },
                    f"Tool '{name}' execution failed: {error}",
                )
                return
            output = getattr(event, "output", None)
            output_str = str(output) if output is not None else None
            self.results["tool"][name] = output
            self._emit(
                {
                    "id": event_id,
                    "type": "tool",
                    "name": name,
                    "status": "completed",
                    "output": output_str,
                    "error": None,
                },
                f"Tool '{name}' execution completed successfully.",
            )

        @crewai_event_bus.on(ToolExecutionErrorEvent)
        def on_tool_execution_error(source, event):
            name = event.tool_name
            event_id = f"tool:{name}"
            error = getattr(event, "error", None)
            self._emit(
                {
                    "id": event_id,
                    "type": "tool",
                    "name": name,
                    "status": "failed",
                    "output": None,
                    "error": str(error) if error is not None else None,
                },
                f"Tool '{name}' error: {error}",
            )

        # @crewai_event_bus.on(CrewKickoffStartedEvent)
        # def on_crew_kickoff_started(source, event):
        #     print("Crew kickoff started.")

        # @crewai_event_bus.on(CrewKickoffCompletedEvent)
        # def on_crew_kickoff_completed(source, event):
        #     print("Crew kickoff completed.")
        #     if getattr(event, "output", None):
        #         print(f"  Result: {event.output}")

        # @crewai_event_bus.on(CrewKickoffFailedEvent)
        # def on_crew_kickoff_failed(source, event):
        #     print("Crew kickoff failed:", getattr(event, "error", None))


def main():
    listener = CustomEventListener()

    crew = Crew(
        agents=[browser_automation_agent],
        tasks=[browser_automation_task],
        process=Process.sequential,
        verbose=True,
    )

    result = crew.kickoff(inputs={"user_task": "Visit https://example.com and report the page title."})
    print("\nFinal Result:\n", result)


if __name__ == "__main__":
    main()
