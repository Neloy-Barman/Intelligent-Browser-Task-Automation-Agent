from phoenix.evals.llm import LLM

from config.llm_config import LLM_TIMEOUT, LM_STUDIO_API_KEY, LM_STUDIO_BASE_URL, LM_STUDIO_MODEL

# Decision LLM used by Phoenix evaluators (ClassificationEvaluator, etc.).
# It points at the local LM Studio server by default.
decision_llm = LLM(
    provider="openai",
    model=LM_STUDIO_MODEL,
    api_key=LM_STUDIO_API_KEY,
    base_url=LM_STUDIO_BASE_URL,
    timeout=LLM_TIMEOUT,
)

__all__ = ["decision_llm"]
