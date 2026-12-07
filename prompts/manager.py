from typing import Any, Literal
from urllib.parse import quote

import httpx
from phoenix.client import Client
from phoenix.client.types.prompts import PromptVersion

from config.eval_config import PHOENIX_BASE_URL
from config.llm_config import LM_STUDIO_MODEL

MessageRole = Literal["system", "user", "assistant"]
TemplateFormat = Literal["F_STRING", "MUSTACHE", "NONE"]

LATEST_PROMPT_VERSION = "latest"
VERSION_LIST_LIMIT = 100
REQUEST_TIMEOUT_SECONDS = 30

_client = Client(base_url=PHOENIX_BASE_URL)


def list_prompt_versions(name: str) -> list[dict[str, Any]]:
    """
    List every version recorded for a prompt, newest first.

    Args:
        name: Identifier for the prompt.

    Returns:
        The raw version payloads.

    Raises:
        httpx.HTTPStatusError: If Phoenix returns an unsuccessful status code.
    """
    url = f"{PHOENIX_BASE_URL}/v1/prompts/{quote(name, safe='')}/versions"
    versions: list[dict[str, Any]] = []
    cursor: str | None = None

    while True:
        params: dict[str, Any] = {"limit": VERSION_LIST_LIMIT}
        if cursor is not None:
            params["cursor"] = cursor
        response = httpx.get(url, params=params, timeout=REQUEST_TIMEOUT_SECONDS)
        response.raise_for_status()
        payload = response.json()
        versions.extend(payload.get("data", []))
        cursor = payload.get("next_cursor")
        if cursor is None:
            return versions


def version_belongs_to_prompt(name: str, version: str) -> bool:
    """
    Return whether a version ID is recorded for the prompt.

    Args:
        name: Identifier for the prompt.
        version: Phoenix prompt version ID.

    Returns:
        True when the version belongs to the prompt.
    """
    return any(item.get("id") == version for item in list_prompt_versions(name))


def create_prompt(
    name: str,
    content: str,
    *,
    role: MessageRole = "system",
    model_name: str = LM_STUDIO_MODEL,
    model_provider: str = "OPENAI",
    template_format: TemplateFormat = "F_STRING",
    temperature: float | None = None,
    max_completion_tokens: int | None = None,
    description: str | None = None,
    metadata: dict[str, Any] | None = None,
    prompt_description: str | None = None,
    tag: str | None = None,
) -> PromptVersion:
    """
    Create a new version of a prompt.

    Phoenix creates the prompt when it does not exist and appends a new version
    when it does.

    Args:
        name: Identifier for the prompt.
        content: Prompt text or system prompt to store.
        role: Message role of the content.
        model_name: Model the prompt is intended for.
        model_provider: Provider of the model.
        template_format: Template syntax used by the content.
        temperature: Sampling temperature stored in the prompt version. When
            omitted, no temperature is stored.
        max_completion_tokens: Maximum completion tokens stored in the prompt
            version. When omitted, no limit is stored.
        description: Description stored on this version.
        metadata: Metadata stored on this version.
        prompt_description: Description stored on the prompt itself.
        tag: Optional tag to attach to the new version.

    Returns:
        The created prompt version.
    """
    messages = [{"role": role, "content": content}]

    invocation_parameters: dict[str, Any] = {}
    if temperature is not None:
        invocation_parameters["temperature"] = temperature
    if max_completion_tokens is not None:
        invocation_parameters["max_completion_tokens"] = max_completion_tokens

    if not invocation_parameters:
        prompt_version = PromptVersion(
            messages,
            model_name=model_name,
            model_provider=model_provider,
            template_format=template_format,
            description=description,
            metadata=metadata,
        )
    else:
        prompt_version = PromptVersion.from_openai(
            {
                "model": model_name,
                "messages": messages,
                **invocation_parameters,
            },
            template_format=template_format,
            description=description,
            metadata=metadata,
            model_provider=model_provider,
        )

    version = _client.prompts.create(
        name=name,
        version=prompt_version,
        prompt_description=prompt_description,
    )
    if tag:
        if not version.id:
            raise ValueError("Phoenix did not return a prompt version ID.")
        set_prompt_tag(version.id, tag)
    return version


def get_prompt(
    name: str,
    *,
    tag: str | None = None,
    version: str | None = None,
) -> PromptVersion:
    """
    Retrieve a prompt version by prompt name.

    Resolution order:
        1. The exact version ID when `version` is a concrete ID that belongs to
           the prompt.
        2. The version carrying `tag` when a tag is given.
        3. The latest version of the prompt.

    A concrete version that does not belong to the prompt falls back directly to
    the latest version, printing a warning.

    Args:
        name: Identifier for the prompt.
        tag: Optional tag that selects a version.
        version: Optional version ID taken from the Phoenix dashboard. The
            sentinel `"latest"` (or `None`) resolves through the tag and then
            the latest version.

    Returns:
        The requested prompt version.

    Raises:
        ValueError: If the prompt or tag is not found.
    """
    if version and version != LATEST_PROMPT_VERSION:
        if version_belongs_to_prompt(name, version):
            return _client.prompts.get(prompt_version_id=version)
        print(
            f"Prompt version {version!r} does not belong to {name!r}; "
            f"falling back to the latest version."
        )
        return _client.prompts.get(prompt_identifier=name)

    if tag:
        try:
            return _client.prompts.get(prompt_identifier=name, tag=tag)
        except Exception as error:
            print(
                f"Prompt {name!r} with tag {tag!r} could not be loaded "
                f"({error}); falling back to the latest version."
            )

    return _client.prompts.get(prompt_identifier=name)


def update_prompt(
    name: str,
    content: str,
    *,
    role: MessageRole = "system",
    model_name: str = LM_STUDIO_MODEL,
    model_provider: str = "OPENAI",
    template_format: TemplateFormat = "F_STRING",
    temperature: float | None = None,
    max_completion_tokens: int | None = None,
    description: str | None = None,
    metadata: dict[str, Any] | None = None,
    tag: str | None = None,
) -> PromptVersion:
    """
    Update a prompt by creating a new version with the new content.

    Phoenix prompt versions are immutable, so the existing version is left
    unchanged and a new version is appended.

    Args:
        name: Identifier for the existing prompt.
        content: New prompt text or system prompt.
        role: Message role of the content.
        model_name: Model the prompt is intended for.
        model_provider: Provider of the model.
        template_format: Template syntax used by the content.
        temperature: Sampling temperature stored in the new version. When
            omitted, no temperature is stored.
        max_completion_tokens: Maximum completion tokens stored in the new
            version. When omitted, no limit is stored.
        description: Description stored on the new version.
        metadata: Metadata stored on the new version.
        tag: Optional tag to attach to the new version.

    Returns:
        The newly created prompt version.

    Raises:
        ValueError: If the prompt does not exist.
    """
    get_prompt(name)
    return create_prompt(
        name,
        content,
        role=role,
        model_name=model_name,
        model_provider=model_provider,
        template_format=template_format,
        temperature=temperature,
        max_completion_tokens=max_completion_tokens,
        description=description,
        metadata=metadata,
        tag=tag,
    )


def update_prompt_info(
    name: str,
    *,
    description: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    Update a prompt's own description or metadata.

    Args:
        name: Identifier for the prompt.
        description: New prompt description. Omit to leave it unchanged.
        metadata: New prompt metadata. Omit to leave it unchanged. The
            existing metadata is replaced as a whole.

    Returns:
        The updated prompt payload.

    Raises:
        ValueError: If neither description nor metadata is provided, or the
            prompt does not exist.
    """
    if description is None and metadata is None:
        raise ValueError("Provide a description or metadata to update.")

    kwargs: dict[str, Any] = {}
    if description is not None:
        kwargs["prompt_description"] = description
    if metadata is not None:
        kwargs["prompt_metadata"] = metadata

    return _client.prompts.update(prompt_identifier=name, **kwargs)


def delete_prompt(name: str) -> None:
    """
    Delete a prompt and all of its versions and tags.

    Args:
        name: Identifier for the prompt.

    Raises:
        ValueError: If the prompt does not exist.
    """
    _client.prompts.delete(prompt_identifier=name)


def set_prompt_tag(
    prompt_version_id: str,
    tag: str,
    description: str | None = None,
) -> None:
    """
    Attach a tag to a prompt version.

    Tag names are unique per prompt, so adding an existing tag to another
    version moves the tag to that version.

    Args:
        prompt_version_id: ID of the prompt version to tag.
        tag: Name of the tag, for example "production".
        description: Optional description of the tag.
    """
    _client.prompts.tags.create(
        prompt_version_id=prompt_version_id,
        name=tag,
        description=description,
    )


def list_prompt_tags(prompt_version_id: str) -> list[dict[str, Any]]:
    """
    List the tags attached to a prompt version.

    Args:
        prompt_version_id: ID of the prompt version.

    Returns:
        The tags attached to the version.
    """
    return _client.prompts.tags.list(prompt_version_id=prompt_version_id)


def get_prompt_content(
    name: str,
    *,
    tag: str | None = None,
    version: str | None = None,
    role: MessageRole | None = None,
) -> str:
    """
    Fetch the text content of a prompt version.

    Args:
        name: Identifier for the prompt.
        tag: Optional tag that selects the version to fetch.
        version: Optional version ID that selects the version to fetch. The
            sentinel `"latest"` (or `None`) resolves through the tag and then
            the latest version.
        role: Optional message role to select a specific message. When
            omitted, the first message's content is returned.

    Returns:
        The content of the selected message.

    Raises:
        ValueError: If the prompt has no messages or no message with the
            requested role.
    """
    prompt_version = get_prompt(name, tag=tag, version=version)
    messages = prompt_version._dumps().get("template", {}).get("messages", [])

    if role is not None:
        for message in messages:
            if message.get("role") == role:
                return message.get("content", "")
        raise ValueError(
            f"Prompt {name!r} has no message with role {role!r}."
        )

    if not messages:
        raise ValueError(f"Prompt {name!r} has no messages.")
    return messages[0].get("content", "")