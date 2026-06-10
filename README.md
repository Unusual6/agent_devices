<!-- /home/jpf/miniconda3/envs/laga/bin/langgraph dev -->

我想做个elisa和prc的实验

# MCP Agent Toolkit

A lightweight Python toolkit for connecting to external MCP (Model Context Protocol) servers via stdio transport and invoking their tools.

## Installation

```bash
pip install -r requirements.txt
```

The only dependency is `mcp>=1.0.0`.

## Quick Start

```python
import asyncio
import json
from mcp_agent import MCPClient

async def main():
    client = MCPClient()
    try:
        # Connect to an MCP server
        await client.connect("amap-maps")

        # List available tools
        tools = await client.list_tools("amap-maps")
        for t in tools:
            print(t.name)

        # Call a tool
        result = await client.call_tool("amap-maps", "maps_geo", {
            "address": "清华大学南门",
            "city": "北京",
        })
        data = json.loads(result[0].text)
        print(data)
    finally:
        await client.cleanup()

asyncio.run(main())
```

Or run the bundled demo:

```bash
python -m mcp.demo
```

## Configuration

Server definitions live in the Qoder `mcp.json` file (single source of truth). The default path is:

```
~/.config/Qoder/<session-id>/SharedClientCache/mcp.json
```

Each entry under `mcpServers` defines a server's `command`, `args`, and `env`. The toolkit merges `os.environ` with the JSON-specified env vars (JSON values take priority).

Example `mcp.json` entry:

```json
{
  "mcpServers": {
    "amap-maps": {
      "command": "npx",
      "args": ["-y", "@amap/amap-maps-mcp-server"],
      "env": { "AMAP_MAPS_API_KEY": "your-key" }
    }
  }
}
```

For the GitHub server, set `GITHUB_PERSONAL_ACCESS_TOKEN` in your environment before running.

## API Reference

### `mcp_agent.client`

**`MCPClient`** — Manages one or more MCP server connections via stdio transport.

- `async connect(name: str, config: ServerConfig | None = None)` — Start an MCP server and create a session.
- `async disconnect(name: str)` — Close a single session.
- `async cleanup()` — Close all sessions and terminate server processes.
- `async list_tools(server_name: str) -> list[Tool]` — Return tools exposed by a server.
- `async call_tool(server_name: str, tool_name: str, arguments: dict[str, Any]) -> list[TextContent]` — Invoke a tool on a server.
- `connected_servers -> list[str]` — Names of currently connected servers.

### `mcp_agent.config`

**`ServerConfig`** — Frozen dataclass with `name`, `command`, `args`, `env`.

- `to_stdio_params() -> dict[str, Any]` — Return a dict compatible with `mcp.StdioServerParameters`.

**Functions:**

- `get_server_config(name: str) -> ServerConfig` — Look up a server config by name (loaded from mcp.json).
- `list_server_names() -> list[str]` — Return all server names found in mcp.json.
# agent_devices
# agent_devices
