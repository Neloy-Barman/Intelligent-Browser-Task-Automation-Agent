from prompts.manager import get_prompt
from prompts.runners.browser_automation_ag_prompt import (
    BROWSER_AGENT_BACKSTORY as FILE_BROWSER_AGENT_BACKSTORY,
    BROWSER_AGENT_GOAL as FILE_BROWSER_AGENT_GOAL,
    BROWSER_AGENT_ROLE as FILE_BROWSER_AGENT_ROLE,
    NAME as BROWSER_AGENT_PROMPT_NAME,
    TAG as BROWSER_AGENT_PROMPT_TAG,
    parse_browser_agent_prompt,
)

# Set to False to read the prompt from
# prompts/runners/browser_automation_ag_prompt.py instead of Phoenix.
USE_PHOENIX_PROMPT = True
# PROMPT_VERSION = "latest"
PROMPT_VERSION = "UHJvbXB0VmVyc2lvbjoxMA=="


if USE_PHOENIX_PROMPT:
    try:
        phoenix_prompt = get_prompt(
            BROWSER_AGENT_PROMPT_NAME,
            tag=BROWSER_AGENT_PROMPT_TAG,
            version=PROMPT_VERSION,
        )
        phoenix_content = phoenix_prompt._dumps()["template"]["messages"][0]["content"]
        BROWSER_AGENT_ROLE, BROWSER_AGENT_GOAL, BROWSER_AGENT_BACKSTORY = (
            parse_browser_agent_prompt(phoenix_content)
        )
    except Exception as error:
        raise RuntimeError(
            f"Could not load the {BROWSER_AGENT_PROMPT_NAME!r} prompt "
            f"(tag {BROWSER_AGENT_PROMPT_TAG!r}, version {PROMPT_VERSION!r}) "
            f"from Phoenix: {error}"
        ) from error
else:
    BROWSER_AGENT_ROLE = FILE_BROWSER_AGENT_ROLE
    BROWSER_AGENT_GOAL = FILE_BROWSER_AGENT_GOAL
    BROWSER_AGENT_BACKSTORY = FILE_BROWSER_AGENT_BACKSTORY

BROWSER_AGENT_BACKSTORY = BROWSER_AGENT_BACKSTORY.strip()
