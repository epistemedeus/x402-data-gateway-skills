import asyncio

from agents import Agent, Runner
from agents.mcp import MCPServerStdio, MCPServerStreamableHttp


async def main() -> None:
    async with MCPServerStreamableHttp(
        name="samedaydesk",
        params={"url": "https://agents.samedaydesk.com/mcp"},
    ) as remote, MCPServerStdio(
        name="x402-mcp-3tool",
        params={
            "command": "npx",
            "args": ["-y", "@neomorphic/x402-mcp-bridge", "--mode", "3tool"],
        },
    ) as local:
        agent = Agent(
            name="SameDayDesk",
            instructions="Use the keyless remote MCP server and the local 3-tool OpenAPI facade. Do not send a wallet key.",
            mcp_servers=[remote, local],
        )
        result = await Runner.run(agent, "Search endpoints for company enrich and describe the best match.")
        print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
