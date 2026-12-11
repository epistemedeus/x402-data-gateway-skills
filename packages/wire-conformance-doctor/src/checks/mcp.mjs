// SPDX-License-Identifier: MIT
// Read-only MCP initialize and tools/list. Hints must be opposite booleans.

import { checkDiscovery } from "./sep2127.mjs";

const PROTOCOL = "2025-11-25";

function rpcBody(id, method) {
  if (method !== "initialize" && method !== "tools/list") throw new Error("refused_method");
  if (method === "initialize") {
    return JSON.stringify({
      jsonrpc: "2.0",
      id,
      method,
      params: {
        protocolVersion: PROTOCOL,
        capabilities: {},
        clientInfo: { name: "wire-conformance-doctor", version: "1.0.0" },
      },
    });
  }
  return JSON.stringify({ jsonrpc: "2.0", id, method, params: {} });
}

function hintsAreXor(tool) {
  const annotations = tool && tool.annotations;
  if (!annotations || typeof annotations !== "object") return false;
  const readOnly = annotations.readOnlyHint;
  const destructive = annotations.destructiveHint;
  if (typeof readOnly !== "boolean" || typeof destructive !== "boolean") return false;
  return readOnly !== destructive;
}

async function postRpc(ctx, endpoint, id, method) {
  return ctx.request(endpoint, {
    method: "POST",
    allowPost: true,
    headers: {
      Accept: "application/json, text/event-stream",
      "Content-Type": "application/json",
      "MCP-Protocol-Version": PROTOCOL,
    },
    body: rpcBody(id, method),
  });
}

export async function checkMcp(pageUrl, ctx) {
  const discovery = await checkDiscovery(pageUrl, ctx);
  if (discovery.outcome === "blocked" || discovery.outcome === "unreachable") return discovery;
  const endpoint = discovery.endpoint;
  if (!endpoint) return discovery;
  const init = await postRpc(ctx, endpoint, 1, "initialize");
  const reasons = [...(discovery.reasons || [])];
  const failureCodes = [...(discovery.failureCodes || [])];
  let initializeOk = 0;
  let tools = 0;
  let hintFailures = 0;
  if (!init.ok) {
    if (init.code === "ssrf_blocked") {
      return { outcome: "blocked", failureCodes: ["ssrf_blocked"], reasons: ["rpc_blocked"], endpoint };
    }
    reasons.push("initialize_transport");
  } else {
    const body = ctx.parseJson(init);
    const result = body && body.result && typeof body.result === "object" ? body.result : null;
    const info = result && result.serverInfo;
    const ok = (init.statusCode === 200 || init.statusCode === 202)
      && result
      && !body.error
      && typeof result.protocolVersion === "string"
      && result.protocolVersion.length > 0
      && result.capabilities
      && typeof result.capabilities === "object"
      && info
      && typeof info.name === "string"
      && info.name.length > 0;
    if (!ok) {
      reasons.push("initialize_rejected");
      failureCodes.push("mcp_initialize_failed");
    } else {
      initializeOk = 1;
      const listed = await postRpc(ctx, endpoint, 2, "tools/list");
      if (!listed.ok) {
        reasons.push("tools_transport");
        failureCodes.push("mcp_tools_list_failed");
      } else {
        const listBody = ctx.parseJson(listed);
        const list = listBody && listBody.result && Array.isArray(listBody.result.tools)
          ? listBody.result.tools
          : null;
        if (!list || listBody.error || (listed.statusCode !== 200 && listed.statusCode !== 202)) {
          reasons.push("tools_rejected");
          failureCodes.push("mcp_tools_list_failed");
        } else {
          tools = list.length;
          for (const tool of list) {
            if (!hintsAreXor(tool)) hintFailures += 1;
          }
          if (hintFailures > 0) {
            reasons.push("hints_xor");
            failureCodes.push("mcp_missing_readonly_hint");
          }
        }
      }
    }
  }
  const sawHttp = discovery.outcome === "http" || init.ok;
  return {
    outcome: sawHttp ? "http" : "unreachable",
    failureCodes: [...new Set(failureCodes)].sort(),
    reasons,
    endpoint,
    metrics: {
      ...(discovery.metrics || {}),
      initializeOk,
      tools,
      hintFailures,
    },
  };
}
