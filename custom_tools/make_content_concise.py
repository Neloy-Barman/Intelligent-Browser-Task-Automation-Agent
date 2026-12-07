from crewai.tools import tool
from openai import OpenAI

from config.llm_config import (
    LM_STUDIO_API_KEY,
    LM_STUDIO_BASE_URL,
    LM_STUDIO_MODEL,
)
from config.tools.make_content_concise import (
    CONCISENESS_PROMPT,
    MAX_COMPLETION_TOKENS,
    REASONING_EFFORT,
    SEED,
    TEMPERATURE,
)

client = OpenAI(
    api_key=LM_STUDIO_API_KEY,
    base_url=LM_STUDIO_BASE_URL,
)


@tool("make_content_concise")
def make_content_concise(user_input: str, content: str) -> str:
    """
    Rewrites content so it is as concise as possible without losing meaning.
    Use this when any text content should be shortened and concise.

    Args:
        user_input: The original user request.
        content: The text content that should be made concise.

    Returns:
        The concise version of the text, or an error message on failure.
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
                f"<content>\n{content}\n</content>"
            ),
        },
    ]

    try:
        completion = client.chat.completions.create(
            model=LM_STUDIO_MODEL,
            messages=messages,
            temperature=TEMPERATURE,
            max_completion_tokens=MAX_COMPLETION_TOKENS,
            seed=SEED,
            reasoning_effort=REASONING_EFFORT,
        )
    except Exception as error:
        return f"Error: {error}"

    return completion.choices[0].message.content or ""


if __name__ == "__main__":
    user_input = "Visit https://qa-playground-automation-testing.onrender.com/ and provide the names of all available products."

    content = """
 # All Available Products from QA Playground

Here are all 16 products available on the website:

## Electronics (6)
- **Wireless Mouse** - $19.99 (120 in stock)
- **Mechanical Keyboard** - $59.99 (45 in stock)
- **USB-C Hub** - $24.50 (80 in stock)
- **Noise Cancelling Headphones** - $129.99 (30 in stock)
- **Portable SSD 1TB** - $89.00 (60 in stock)
- **Webcam 1080p** - $44.99 (Out of stock)

## Books (3)
- **Clean Code** - $34.99 (50 in stock)
- **The Pragmatic Programmer** - $39.99 (40 in stock)
- **Automate the Boring Stuff** - $29.50 (70 in stock)

## Clothing (3)
- **QA Playground T-Shirt** - $14.99 (200 in stock)
- **Hoodie - Debug Mode** - $34.00 (90 in stock)
- **Baseball Cap** - $12.00 (150 in stock)

## Home (4)
- **Standing Desk Mat** - $27.75 (55 in stock)
- **Desk Lamp LED** - $21.99 (65 in stock)
- **Ceramic Mug - 99 Bugs** - $9.99 (300 in stock)
- **Plant - Office Succulent** - $8.50 (110 in stock)
"""
    output = make_content_concise.run(user_input=user_input, content=content)
    print(output)
