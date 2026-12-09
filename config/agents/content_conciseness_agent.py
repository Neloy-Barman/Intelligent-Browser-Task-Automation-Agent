from prompts.manager import get_prompt
from prompts.runners.content_conciseness_ag_prompt import (
    CONTENT_CONCISENESS_AGENT_BACKSTORY as FILE_CONTENT_CONCISENESS_AGENT_BACKSTORY,
    CONTENT_CONCISENESS_AGENT_GOAL as FILE_CONTENT_CONCISENESS_AGENT_GOAL,
    CONTENT_CONCISENESS_AGENT_ROLE as FILE_CONTENT_CONCISENESS_AGENT_ROLE,
    NAME as CONTENT_CONCISENESS_AGENT_PROMPT_NAME,
    TAG as CONTENT_CONCISENESS_AGENT_PROMPT_TAG,
    parse_content_conciseness_agent_prompt,
)

# Set to False to read the prompt from
# prompts/runners/content_conciseness_agent_prompt.py instead of Phoenix.
USE_PHOENIX_PROMPT = False
PROMPT_VERSION = "latest"

if USE_PHOENIX_PROMPT:
    try:
        phoenix_prompt = get_prompt(
            CONTENT_CONCISENESS_AGENT_PROMPT_NAME,
            tag=CONTENT_CONCISENESS_AGENT_PROMPT_TAG,
            version=PROMPT_VERSION,
        )
        phoenix_content = phoenix_prompt._dumps()["template"]["messages"][0]["content"]
        CONTENT_CONCISENESS_AGENT_ROLE, CONTENT_CONCISENESS_AGENT_GOAL, CONTENT_CONCISENESS_AGENT_BACKSTORY = (
            parse_content_conciseness_agent_prompt(phoenix_content)
        )
    except Exception as error:
        raise RuntimeError(
            f"Could not load the {CONTENT_CONCISENESS_AGENT_PROMPT_NAME!r} prompt "
            f"(tag {CONTENT_CONCISENESS_AGENT_PROMPT_TAG!r}, version {PROMPT_VERSION!r}) "
            f"from Phoenix: {error}"
        ) from error
else:
    CONTENT_CONCISENESS_AGENT_ROLE = FILE_CONTENT_CONCISENESS_AGENT_ROLE
    CONTENT_CONCISENESS_AGENT_GOAL = FILE_CONTENT_CONCISENESS_AGENT_GOAL
    CONTENT_CONCISENESS_AGENT_BACKSTORY = FILE_CONTENT_CONCISENESS_AGENT_BACKSTORY
