from prompts.manager import get_prompt
from prompts.runners.conciseness_prompt import (
    NAME as CONCISENESS_PROMPT_NAME,
    TAG as CONCISENESS_PROMPT_TAG,
)

try:
    phoenix_prompt = get_prompt(CONCISENESS_PROMPT_NAME, tag=CONCISENESS_PROMPT_TAG)
    phoenix_dump = phoenix_prompt._dumps()
    CONCISENESS_PROMPT = phoenix_dump["template"]["messages"][0]["content"]
    TEMPERATURE = phoenix_dump["invocation_parameters"]["openai"]["temperature"]
    MAX_COMPLETION_TOKENS = phoenix_dump["invocation_parameters"]["openai"][
        "max_completion_tokens"
    ]
except Exception as error:
    raise RuntimeError(
        f"Could not load the {CONCISENESS_PROMPT_NAME!r} prompt "
        f"(tag {CONCISENESS_PROMPT_TAG!r}) from Phoenix: {error}"
    ) from error
