## MCP Server Project with LLaMA

This project is an **MCP (Model Context Protocol) server** designed to work with **MCP-capable clients** and **LLaMA-based models**.  
It exposes tools (like the ones in `leave_tools.py`) and a simple UI (`ui_app.py`) so that an MCP client or agent can call these tools through LLaMA.

### Key Features
- **MCP server**: Implements an MCP-compatible server entry point in `main.py`.
- **LLaMA integration**: Intended to be used with LLaMA (or LLaMA-based) models that support MCP, letting the model call tools dynamically.
- **Tooling**: Example tools for working with leave/repetitive tasks are defined in `leave_tools.py`.
- **Sample client**: `sample_request.py` shows how to send MCP-style requests for testing.
- **Simple UI**: `ui_app.py` provides a basic interface for interacting with the server.


