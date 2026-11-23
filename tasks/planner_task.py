from crewai import Task

from agents.planner_agent import planner_agent

planner_task = Task(
    description="""
Assigned Task: {user_task}
""",
    expected_output="""
A sequential checklist of the implementation steps with clearly mentioned: 
- The task to perform
- The relevant tool to use(If any)
""",
    agent=planner_agent,
    verbose=True,
)
