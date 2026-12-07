# python manual_mcp_tools.py

import sys

sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")

from mcp import StdioServerParameters

from crewai_tools import MCPServerAdapter

from mcp_servers.playwright_mcp import build_playwright_env


def main():
    params = StdioServerParameters(
        command="npx",
        args=["-y", "@playwright/mcp@latest"],
        env=build_playwright_env(),
    )

    with MCPServerAdapter(params) as tools:

        for tool in tools:
            # print(f"{tool.name}: {tool.description_updated}; {tool.result_schema}")
            print("-------------------")
            print(f"{tool.description}")
            print(f"Result Schema: {tool.result_schema}")
            print("-------------------")
        # # Show the full description of browser_fill_form
        # fill_tool = tools["browser_fill_form"]
        # print("\n=== Full description for browser_fill_form ===")
        # print(fill_tool.result_as_answer)
        # print("=== End description ===\n")

        # # Navigate to the login page
        # nav_tool = tools["browser_navigate"]
        # print("Running browser_navigate ...")
        # nav_result = nav_tool.run(
        #     url="https://qa-playground-automation-testing.onrender.com/login"
        # )
        # print(nav_result)

        # # Take a snapshot to see the form fields
        # print("\nRunning browser_snapshot ...")
        # snap_result = tools["browser_snapshot"].run(
        #     target="", filename="", depth=10, boxes=False
        # )
        # print(snap_result)

        # # Fill the login form fields using refs from the snapshot
        # print("\nRunning browser_fill_form ...")
        # fill_result = fill_tool.run(
        #     fields=[
        #         {
        #             # "element": "Email field",
        #             "element": "textbox 'Email'",
        #             "target": "e21",
        #             "name": "Email",
        #             "type": "textbox",
        #             "value": "demo@example.com",
        #         },
        #         {
        #             # "element": "Password field",
        #             "element": "textbox 'Password'",
        #             "target": "e25",
        #             "name": "Password",
        #             "type": "textbox",
        #             "value": "demo_password",
        #         },
        #     ]
        # )
        # print(fill_result)
        # print("Type of fill_result:", type(fill_result))

        # # Click the Login button to submit the form
        # print("\nRunning browser_click on Login button ...")
        # click_result = tools["browser_click"].run(
        #     element="Login button",
        #     target="e26",
        #     doubleClick=False,
        #     button="left",
        #     modifiers=[],
        # )
        # print(click_result)

        # # Take a snapshot to see the result after login
        # print("\nRunning browser_snapshot after login ...")
        # after_result = tools["browser_snapshot"].run(
        #     target="", filename="", depth=10, boxes=False
        # )
        # print(after_result)


if __name__ == "__main__":
    main()
