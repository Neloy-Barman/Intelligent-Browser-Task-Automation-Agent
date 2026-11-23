from crewai import Task

from agents.browser_automation_agent import browser_automation_agent

browser_automation_task = Task(
    description="""
Task Description: {user_task}

You have to follow the instructions and rules embedded. 
Finally prepare the answser and respond back to the user.
""",
    expected_output="""
The result requested by the user, stated clearly and in a well-formatted way.
""",
    agent=browser_automation_agent,
    verbose=True,
)
