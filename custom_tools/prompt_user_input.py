from crewai.tools import tool


@tool("prompt_user_input")
def prompt_user_input(question: str) -> str:
    """
    Ask the human user for missing information.
    Use this tool when you do not have sufficient data to work on and
    you think that the user did not provide complete info that are required.

    Args:
        question: The question to present to the user.

    Returns:
        The user's answer as a string.
    """
    try:
        answer = input(f"\n{question}\n> ").strip()
        return answer if answer else "User did not provide the answer to the question."
    except (EOFError, KeyboardInterrupt) as e:
        return f"Error: {e}"
