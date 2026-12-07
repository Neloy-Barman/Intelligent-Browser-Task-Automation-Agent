from prompts.manager import get_prompt
from prompts.runners.correctness_evaluator_prompt import (
    NAME as CORRECTNESS_PROMPT_NAME,
    TAG as CORRECTNESS_PROMPT_TAG,
)

PROMPT_VERSION = "latest"

try:
    phoenix_prompt = get_prompt(
        CORRECTNESS_PROMPT_NAME,
        tag=CORRECTNESS_PROMPT_TAG,
        version=PROMPT_VERSION,
    )
    phoenix_dump = phoenix_prompt._dumps()
    invocation_parameters = phoenix_dump["invocation_parameters"]["openai"]
    CORRECTNESS_PROMPT = phoenix_dump["template"]["messages"][0]["content"]
    TEMPERATURE = invocation_parameters["temperature"]
    MAX_COMPLETION_TOKENS = invocation_parameters.get("max_completion_tokens")
except Exception as error:
    raise RuntimeError(
        f"Could not load the {CORRECTNESS_PROMPT_NAME!r} prompt "
        f"(tag {CORRECTNESS_PROMPT_TAG!r}, version {PROMPT_VERSION!r}) "
        f"from Phoenix: {error}"
    ) from error
