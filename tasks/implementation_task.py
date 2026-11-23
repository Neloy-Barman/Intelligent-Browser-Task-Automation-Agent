from crewai import Task

from agents.implementation_agent import implementation_agent
from tasks.planner_task import planner_task

implementation_task = Task(
    description=(
        "Utilizing the avaialable tools, execute the plan assigned to you step-by-step, and report the results."
    ),
    expected_output="""
The task checklist with the answer of each step.
""",
    agent=implementation_agent,
    context=[
        planner_task,
    ],
    verbose=True,
)
