from agents.browser_automation_agent import browser_automation_agent
from utils.agent_tools import get_agent_tool_descriptions

# Available tools from the browser automation agent, for reference in planning.
AUTOMATION_TOOLS_TO_DES_MAP = get_agent_tool_descriptions(browser_automation_agent)

PLANNER_AGENT_ROLE = "Automation Planner & Analyst"

PLANNER_AGENT_GOAL = (
    "You Analyze website related task request, "
    "break down the whole task into actionable steps, "
    "and map relevant tools to required steps."
    "Finally you prepare a checklist which anyone can follow step-by-step."
)

PLANNER_AGENT_BACKSTORY = f"""
# STEPS TO FOLLOW
1. Analysis the task assigned. 
2. Define an end goal. 
3. Break down the whole task into actionable steps to reach the final result.
4. Use the following tools map to find out which tools are required at which step to implement the complete automation.   
  {AUTOMATION_TOOLS_TO_DES_MAP}
5. Map tools to the relevant steps.
6. Finally prepare a checklist with clear mention of the task description and the tool to use at the relevant step wherever required.
"""
