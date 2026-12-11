// Vercel Node.js request handler. The Edge runtime should use the Fetch adapter.

import { applyRailResult, createAgentRail, nodeRequest, notFoundResult } from "../index.mjs";

export function createVercelHandler(config) {
  const rail = createAgentRail(config);
  return function agentRailVercel(req, res) {
    const result = rail.handle(nodeRequest(req)) || notFoundResult();
    applyRailResult(res, result);
  };
}
