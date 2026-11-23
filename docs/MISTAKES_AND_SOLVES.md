# Mistakes and Solves

This file documents mistakes encountered while building the browser automation
agent and the approaches taken to solve them.

---

## MCP tool calls lose browser context (stale refs / empty snapshots)

### Scenario
Task: navigate to a website and report how many orders have been placed.

### Manual breakdown of the task
1. Use `browser_navigate` to open the website.
2. Read the returned snapshot and determine whether the login page is shown.
3. If needed, navigate to the login URL using the link found in the snapshot.
4. Take another snapshot to confirm the login page and identify required fields
   (email and password).
5. Prompt the user for missing credentials.
6. Use `browser_fill_form` to fill the login fields.
7. Verify login succeeded by checking the resulting page.

### Mistake
- The agent called `browser_navigate`, got a snapshot reference, then called
  `browser_fill_form` with refs from that snapshot.
- The tool returned an error: the ref was not found in the current page snapshot,
  and suggested capturing a new snapshot.
- Re-running `browser_snapshot` from scratch returned an empty result because it
  had no context of the previous navigation.
- The agent then repeated the same calls in a loop, exhausting tokens or
  requiring manual intervention.

### Root cause
- Each MCP tool invocation created a **new MCP server connection**, so the
  browser context (page, refs, DOM) was lost between calls.
- The agent had no way to keep the connection alive across steps, so every
  tool call started fresh and refs became invalid.

### Attempts tried
- Asked the agent not to close the web page between tool calls, hoping the
  browser context would persist.
- This did not work because the issue was not the agent closing the page; it
  was that each tool call created a fresh MCP server connection, losing all
  context regardless of agent instructions.

### Approach to solve
- Investigate the CrewAI MCP server documentation to find how to keep a single
  MCP connection alive for the whole session instead of reconnecting per call.
- Configure the MCP server so connection state persists across tool calls
  (e.g., via caching/session options or a shared client).
- Update tool usage so refs are always taken from the most recent snapshot
  within the same session, or prefer stable CSS selectors over volatile refs.
- Consider wrapping MCP calls in a helper that reuses a persistent connection
  and validates refs before acting.
