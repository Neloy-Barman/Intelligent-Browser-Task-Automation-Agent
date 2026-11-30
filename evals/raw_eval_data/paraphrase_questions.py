# Run command: python evals/raw_eval_data/paraphrase_questions.py
# (or: python scripts/paraphrase_questions.py)

import csv
import os
import random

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

CSV_PATH = os.path.join(os.path.dirname(__file__), "information_retrieval.csv")


def main():
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        rows = list(reader)

    if "previous_question" not in fieldnames:
        fieldnames = ["previous_question"] + fieldnames

    for row in rows:
        if "previous_question" not in row or not row.get("previous_question"):
            row["previous_question"] = row["question"]
        question = row["previous_question"]
        nav = random.choice(NAVIGATION_SENTENCES)
        if random.choice([True, False]):
            row["question"] = f"{nav} {question}"
        else:
            row["question"] = f"{question} {nav}"

    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Updated {len(rows)} rows in {CSV_PATH}")


if __name__ == "__main__":
    main()
