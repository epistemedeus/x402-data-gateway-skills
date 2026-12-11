import { Agent, MCPServerStdio, MCPServerStreamableHttp, run } from "@openai/agents";

const remote = new MCPServerStreamableHttp({
  name: "samedaydesk",
  url: "https://agents.samedaydesk.com/mcp",
});

const local = new MCPServerStdio({
  name: "x402-mcp-3tool",
  command: "npx",
  args: ["-y", "@neomorphic/x402-mcp-bridge", "--mode", "3tool"],
});

await remote.connect();
await local.connect();
try {
  const agent = new Agent({
    name: "SameDayDesk",
    instructions: "Use the keyless remote MCP server and the local 3-tool OpenAPI facade. Do not send a wallet key.",
    mcpServers: [remote, local],
  });
  const result = await run(agent, "Search endpoints for company enrich and describe the best match.");
  console.log(result.finalOutput);
} finally {
  await local.close();
  await remote.close();
}
