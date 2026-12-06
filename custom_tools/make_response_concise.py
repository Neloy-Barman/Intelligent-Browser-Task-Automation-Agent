from crewai.tools import tool
from openai import OpenAI

from config.llm_config import (
    LM_STUDIO_API_KEY,
    LM_STUDIO_BASE_URL,
    LM_STUDIO_MODEL,
)
from config.tools.make_response_concise import (
    CONCISENESS_PROMPT,
    MAX_COMPLETION_TOKENS,
    TEMPERATURE,
)

client = OpenAI(
    api_key=LM_STUDIO_API_KEY,
    base_url=LM_STUDIO_BASE_URL,
)


@tool("make_response_concise")
def make_response_concise(user_input: str, response: str) -> str:
    """
    Rewrite an answer so it is as concise as possible without losing meaning.

    Use this when the final answer should be shortened while keeping every fact,
    number, name, code snippet, and conclusion from the original response.

    Args:
        user_input: The original user request.
        response: The full response that should be made concise.

    Returns:
        The concise version of the response, or an error message on failure.
    """
    messages = [
        {
            "role": "system",
            "content": CONCISENESS_PROMPT,
        },
        {
            "role": "user",
            "content": (
                f"<input>\n{user_input}\n</input>\n\n"
                f"<output>\n{response}\n</output>"
            ),
        },
    ]

    try:
        completion = client.chat.completions.create(
            model=LM_STUDIO_MODEL,
            messages=messages,
            temperature=TEMPERATURE,
            max_completion_tokens=MAX_COMPLETION_TOKENS,
        )
    except Exception as error:
        return f"Error: {error}"

    return completion.choices[0].message.content or ""
