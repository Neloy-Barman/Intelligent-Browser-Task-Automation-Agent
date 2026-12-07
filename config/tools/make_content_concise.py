from prompts.manager import get_prompt
from prompts.runners.conciseness_prompt import (
    MAX_COMPLETION_TOKENS as FILE_MAX_COMPLETION_TOKENS,
    NAME as CONCISENESS_PROMPT_NAME,
    PROMPT as FILE_CONCISENESS_PROMPT,
    TAG as CONCISENESS_PROMPT_TAG,
    TEMPERATURE as FILE_TEMPERATURE,
)

# Call parameters that are not stored with the Phoenix prompt, so they apply to
# both the Phoenix and the file-backed prompt source.
SEED = 42
REASONING_EFFORT = "none"

# Set to False to read the prompt and its parameters from
# prompts/runners/conciseness_prompt.py instead of Phoenix.
USE_PHOENIX_PROMPT = False
PROMPT_VERSION = "latest"

if USE_PHOENIX_PROMPT:
    try:
        phoenix_prompt = get_prompt(
            CONCISENESS_PROMPT_NAME,
            tag=CONCISENESS_PROMPT_TAG,
            version=PROMPT_VERSION,
        )
        phoenix_dump = phoenix_prompt._dumps()
        CONCISENESS_PROMPT = phoenix_dump["template"]["messages"][0]["content"]
        TEMPERATURE = phoenix_dump["invocation_parameters"]["openai"]["temperature"]
        MAX_COMPLETION_TOKENS = phoenix_dump["invocation_parameters"]["openai"][
            "max_completion_tokens"
        ]
    except Exception as error:
        raise RuntimeError(
            f"Could not load the {CONCISENESS_PROMPT_NAME!r} prompt "
            f"(tag {CONCISENESS_PROMPT_TAG!r}, version {PROMPT_VERSION!r}) "
            f"from Phoenix: {error}"
        ) from error
else:
    CONCISENESS_PROMPT = FILE_CONCISENESS_PROMPT
    TEMPERATURE = FILE_TEMPERATURE
    MAX_COMPLETION_TOKENS = FILE_MAX_COMPLETION_TOKENS
