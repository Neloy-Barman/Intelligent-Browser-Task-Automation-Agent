# Run command: python manual_prompt_version_check.py

import sys

sys.stdout.reconfigure(encoding="utf-8")

from prompts.manager import LATEST_PROMPT_VERSION, get_prompt, list_prompt_tags
from prompts.runners.browser_automation_ag_prompt import (
    NAME as BROWSER_AGENT_PROMPT_NAME,
    TAG as BROWSER_AGENT_PROMPT_TAG,
)

# Replace "latest" with a Phoenix version ID (e.g. "UHJvbXB0VmVyc2lvbjoxMA==")
# to check that the exact version is fetched.
# PROMPT_VERSION = LATEST_PROMPT_VERSION
PROMPT_VERSION = "UHJvbXB0VmVyc2lvbjoxMA=="


def main():
    prompt = get_prompt(
        BROWSER_AGENT_PROMPT_NAME,
        tag=BROWSER_AGENT_PROMPT_TAG,
        version=PROMPT_VERSION,
    )
    dump = prompt._dumps()
    messages = dump.get("template", {}).get("messages", [])
    content = messages[0].get("content", "") if messages else ""
    invocation = dump.get("invocation_parameters", {}).get("openai", {})
    tags = [item.get("name") for item in list_prompt_tags(prompt.id)]

    print("=" * 70)
    print(f"{BROWSER_AGENT_PROMPT_NAME}  (tag {BROWSER_AGENT_PROMPT_TAG!r})")
    print("=" * 70)
    print(f"  version        : {PROMPT_VERSION}")
    print(f"  version id     : {prompt.id}")
    print(f"  tags           : {tags}")
    print(f"  temperature    : {invocation.get('temperature')}")
    print(f"  max tokens     : {invocation.get('max_completion_tokens')}")
    print(f"  content length : {len(content)}")
    print("  content:")
    print(content)


if __name__ == "__main__":
    main()
