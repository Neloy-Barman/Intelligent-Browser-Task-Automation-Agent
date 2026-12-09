from .base_config import BASE_DIR

# Playwright MCP settings.
# These are not secrets, so they live in a regular module instead of .env.
PLAYWRIGHT_BROWSER = "chrome"  # chrome, chromium, firefox, webkit, msedge
PLAYWRIGHT_HEADLESS = True  # Run the browser in headless mode when True
PLAYWRIGHT_TIMEOUT_NAVIGATION = 60000  # ms; set to None to use the default
PLAYWRIGHT_TIMEOUT_ACTION = None  # ms; set to None to use the default
PLAYWRIGHT_TIMEOUT_SETTLE = None  # ms; set to None to use the default
PLAYWRIGHT_CODEGEN = (
    "python"  # codegen language: typescript, python, java, csharp, none
)

# Folder where Playwright MCP saves generated snapshot files.
PLAYWRIGHT_MCP_OUTPUT_DIR = BASE_DIR / "playwright-mcp"

# Tools to exclude from the Playwright MCP server (blocked take precedence).
PLAYWRIGHT_BLOCKED_TOOLS = ["browser_run_code_unsafe"]

PLAYWRIGHT_MCP_ISOLATED = False
