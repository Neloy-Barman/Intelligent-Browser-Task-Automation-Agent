from crewai import Task
from tasks.browser_automation_task import browser_automation_task
from agents.content_conciseness_agent import content_conciseness_agent

content_conciseness_task = Task(
    description="""
Task Description: The user asked: {user_task}

Rewrite the answer for the user's request into the most concise final answer.

Finally, return the concise answer as your final response.
""",
    expected_output="""
The final concise answer requested by the user, stated clearly and in a well-formatted way.
""",
    agent=content_conciseness_agent,
    verbose=True,
    context=[browser_automation_task,],
)
