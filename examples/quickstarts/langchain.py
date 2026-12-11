import asyncio

from langchain.mcp import MCPAdapter

# Requires langchain[mcp]>=1.4.0. The adapter infers HTTP from url and stdio from command.
CONFIG = {
    "mcpServers": {
        "samedaydesk": {"url": "https://agents.samedaydesk.com/mcp"},
        "x402-mcp-3tool": {
            "command": "npx",
            "args": ["-y", "@neomorphic/x402-mcp-bridge", "--mode", "3tool"],
        },
    }
}


async def main() -> None:
    async with MCPAdapter(CONFIG) as adapter:
        tools = await adapter.list_tools()
        print([tool.name for tool in tools])


if __name__ == "__main__":
    asyncio.run(main())
