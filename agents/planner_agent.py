from crewai import Agent

from config.agents.planner_agent import (
    PLANNER_AGENT_BACKSTORY,
    PLANNER_AGENT_GOAL,
    PLANNER_AGENT_ROLE,
)
from llm_providers import llm

planner_agent = Agent(
    role=PLANNER_AGENT_ROLE,
    goal=PLANNER_AGENT_GOAL,
    backstory=PLANNER_AGENT_BACKSTORY,
    llm=llm,
    verbose=True,
)
