import os
import shutil
import sys

# Register Phoenix tracing for this project (global registration).
import tracing.phoenix_tracing  # noqa: F401

# from config.playwright_config import PLAYWRIGHT_MCP_OUTPUT_DIR
# from crew import crew

from browser_automation_crew import BrowserAutomationCrew


def main():
    # Direct task input (edit this value as needed)
    # user_task = "Visit https://qa-playground-automation-testing.onrender.com/ and provide the names of all available products."

    # user_task = "Visit https://qa-playground-automation-testing.onrender/ and provide the names of all available products."

    user_task = "Visit https://qa-playground-automation-testing.onrender.com/ and tell me how many orders I have placed."

    user_task = "Visit https://qa-playground-automation-testing.onrender.com/ and tell me what this website is about."

    # user_task = "Provide me with all the book names from qa-playground-automation-testing.onrender.com"

    # user_task = (
    #     "What products are out-of-stock qa-playground-automation-testing.onrender.com"
    # )

    # user_task = "How many stocks available for wireless mouse? Check at qa-playground-automation-testing.onrender.com"

    # user_task = "How many stocks available for wireless mouse?"
    # user_task = (
    #     "Price for wireless mouse? qa-playground-automation-testing.onrender.com"
    # )

    # user_task = "Price for wireless mouse in https://www.daraz.com.bd/#?"

    #     user_task = """
    # 1. Navigate to https://qa-playground-automation-testing.onrender.com/login
    # 2. Do NOT close the running web page.
    # 3. Locate elements to input for login.
    # 4. Do NOT close the running web page.
    # 5. Login using email address: charlie@qaplayground.test and password: Customer123!
    # 6. Do NOT close the running web page.
    # 7. Tell me my name.
    # """

    # Prompt-based input (commented out for now)
    # user_task = input("Enter the browser automation task: ").strip()
    # if not user_task:
    #     print("No task provided. Exiting.")
    #     sys.exit(1)

    try:
        crew = BrowserAutomationCrew()

        result = crew.run(user_task)

        # from crewai_tools import FileReadTool
        # from config.base_config import BASE_DIR

        # result = FileReadTool(
        #     base_dir=str(
        #         BASE_DIR,
        #     ),
        # ).run(file_path="playwright-mcp\page-2026-11-21T12-40-28-917Z.yml")

        print("\nResult:\n", result)

    finally:
        # Clean up Playwright MCP generated snapshot files
        # shutil.rmtree(PLAYWRIGHT_MCP_OUTPUT_DIR, ignore_errors=True)
        pass


if __name__ == "__main__":
    main()
