from mcp.server.fastmcp import FastMCP
from typing import List

from leave_tools import (
    get_leave_balance as core_get_leave_balance,
    apply_leave as core_apply_leave,
    get_leave_history as core_get_leave_history,
    get_greeting as core_get_greeting,
)


# Create MCP server
mcp = FastMCP("LeaveManager")


@mcp.tool()
def get_leave_balance(employee_id: str) -> str:
    """Check how many leave days are left for the employee."""
    return core_get_leave_balance(employee_id)


@mcp.tool()
def apply_leave(employee_id: str, leave_dates: List[str]) -> str:
    """
    Apply leave for specific dates (e.g., ["2025-04-17", "2025-05-01"]).
    """
    return core_apply_leave(employee_id, leave_dates)


@mcp.tool()
def get_leave_history(employee_id: str) -> str:
    """Get leave history for the employee."""
    return core_get_leave_history(employee_id)


@mcp.resource("greeting://{name}")
def get_greeting(name: str) -> str:
    """Get a personalized greeting."""
    return core_get_greeting(name)


if __name__ == "__main__":
    mcp.run()