from crewai import Crew, Process

from agents.browser_automation_agent import browser_automation_agent
from callbacks.crew_callbacks import cleanup_playwright_snapshots
from tasks.browser_automation_task import browser_automation_task

crew = Crew(
    agents=[
        browser_automation_agent,
    ],
    tasks=[
        browser_automation_task,
    ],
    process=Process.sequential,
    verbose=True,
    tracing=False,
    after_kickoff_callbacks=[
        cleanup_playwright_snapshots,
    ],
)

# # Multi-agent variant (planner + implementation), kept for reference:
# from agents.implementation_agent import implementation_agent
# from agents.planner_agent import planner_agent
# from tasks.implementation_task import implementation_task
# from tasks.planner_task import planner_task

# crew = Crew(
#     agents=[
#         planner_agent,
#         implementation_agent,
#     ],
#     tasks=[
#         planner_task,
#         implementation_task,
#     ],
#     process=Process.sequential,
#     verbose=True,
#     after_kickoff_callbacks=[
#         cleanup_playwright_snapshots,
#     ],
# )
