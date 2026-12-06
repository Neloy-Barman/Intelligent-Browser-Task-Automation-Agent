from prompts.manager import get_prompt
from prompts.runners.browser_automation_ag_prompt import (
    NAME as BROWSER_AGENT_PROMPT_NAME,
    TAG as BROWSER_AGENT_PROMPT_TAG,
    parse_browser_agent_prompt,
)

try:
    phoenix_prompt = get_prompt(BROWSER_AGENT_PROMPT_NAME, tag=BROWSER_AGENT_PROMPT_TAG)
    phoenix_content = phoenix_prompt._dumps()["template"]["messages"][0]["content"]
    BROWSER_AGENT_ROLE, BROWSER_AGENT_GOAL, BROWSER_AGENT_BACKSTORY = (
        parse_browser_agent_prompt(phoenix_content)
    )
except Exception as error:
    raise RuntimeError(
        f"Could not load the {BROWSER_AGENT_PROMPT_NAME!r} prompt "
        f"(tag {BROWSER_AGENT_PROMPT_TAG!r}) from Phoenix: {error}"
    ) from error

BROWSER_AGENT_BACKSTORY = BROWSER_AGENT_BACKSTORY.strip()
