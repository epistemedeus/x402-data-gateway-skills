// Web Fetch adapter. No node:* imports. Use this on Cloudflare Workers and Vercel Edge.

import { createAgentRail, notFoundResult } from "../index.mjs";

export function createFetchHandler(config) {
  const rail = createAgentRail(config);
  return function agentRailFetch(request) {
    const url = new URL(request.url);
    const headers = {};
    request.headers.forEach((value, key) => {
      headers[key] = value;
    });
    const result = rail.handle({
      method: request.method,
      path: url.pathname,
      search: url.search,
      headers,
    }) || notFoundResult();
    return new Response(result.body, { status: result.status, headers: result.headers });
  };
}
