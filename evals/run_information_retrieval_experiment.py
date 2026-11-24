# Run command: python evals/run_information_retrieval_experiment.py

import os
import sys
import random
import json

URL = "https://qa-playground-automation-testing.onrender.com/"

NAVIGATION_SENTENCES = [
    f"Go to {URL} and find the answer there.",
    f"Please visit {URL}.",
    f"Open this website: {URL}",
    f"Navigate to {URL} and take a look around.",
    f"Here's the link: {URL}",
    f"Use the website at {URL} to figure this out.",
    f"You can find everything you need at {URL}.",
    f"Check out {URL} and see what's there.",
    f"Head over to {URL} and browse the site.",
    f"The site is {URL}, so open it up in the browser.",
    f"Start at {URL} and navigate wherever you need to.",
    f"Can you go to {URL} for me?",
    f"Look it up on {URL}.",
    f"Browse to {URL} and use only what you find there.",
    f"This is about the demo shop at {URL}.",
    f"Website: {URL}",
    f"I was looking at {URL} earlier and got curious.",
    f"Please check {URL} to confirm rather than guessing.",
    f"The answer is somewhere on {URL}, so have a look around.",
    f"can u open {URL} and check?",
]

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from browser_automation_crew import BrowserAutomationCrew
from config.eval_config import (
    DATASET_B_DESCRIPTION,
    DATASET_B_INPUT_KEY,
    DATASET_B_NAME,
)
from evals.experiment_runner import ExperimentRunner

# Single crew instance reused for all examples
_browser_crew = BrowserAutomationCrew()


def _extract_tool_calls(result):
    """Extract tool calls (with sequence numbers) from a crew run result."""
    tool_calls_list = []
    try:
        tasks_output = getattr(result, "tasks_output", None) or []
        if not tasks_output:
            return tool_calls_list
        messages = getattr(tasks_output[0], "messages", None) or []
        results_map = {
            m.get("tool_call_id"): m for m in messages if "tool_call_id" in m
        }
        seq = 0
        for msg in messages:
            if "tool_calls" in msg and msg["tool_calls"]:
                seq += 1
                for tc in msg["tool_calls"]:
                    res_msg = results_map.get(tc.get("id"), {}) or {}
                    tool_calls_list.append(
                        {
                            "sequence": seq,
                            "tool_name": tc.get("function", {}).get("name"),
                            "arguments": tc.get("function", {}).get("arguments"),
                            "content": res_msg.get("content", ""),
                        }
                    )
    except Exception as e:
        print(f"Error extracting tool calls: {e}")
    return tool_calls_list


def task(example):
    """Run the browser automation crew for a single dataset example."""
    question = example.input[DATASET_B_INPUT_KEY]
    nav = random.choice(NAVIGATION_SENTENCES)
    if random.choice([True, False]):
        merged = f"{nav} {question}"
    else:
        merged = f"{question} {nav}"
    result = _browser_crew.run(merged)
    return {
        "agent_output": str(result),
        "tool_calls_sequence": _extract_tool_calls(result),
    }


def main():
    experiment_name = "information-retrieval-run"

    print("=" * 60)
    print("🚀 EXPERIMENT STARTED")
    print(f"   Name: {experiment_name}")
    print("=" * 60)
    runner = ExperimentRunner()

    exp = runner.run(
        dataset_name=DATASET_B_NAME,
        task=task,
        experiment_name=experiment_name,
        evaluators=None,
        limit=1,
        experiment_description=DATASET_B_DESCRIPTION,
    )

    print("=" * 60)
    print("✅ EXPERIMENT FINISHED")
    print("=" * 60)
    print("Experiment:")
    print("  Experiment ID:", exp.get("experiment_id", None))
    print("  Dataset ID:", exp.get("dataset_id", None))


if __name__ == "__main__":
    main()
