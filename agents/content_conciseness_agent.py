from crewai import Agent

from config.agents.content_conciseness_agent import (
    CONTENT_CONCISENESS_AGENT_BACKSTORY,
    CONTENT_CONCISENESS_AGENT_GOAL,
    CONTENT_CONCISENESS_AGENT_ROLE,
)
from llm_providers import llm

content_conciseness_agent = Agent(
    role=CONTENT_CONCISENESS_AGENT_ROLE,
    goal=CONTENT_CONCISENESS_AGENT_GOAL,
    backstory=CONTENT_CONCISENESS_AGENT_BACKSTORY,
    llm=llm,
    verbose=True,
)
