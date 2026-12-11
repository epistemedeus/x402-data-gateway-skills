// SPDX-License-Identifier: MIT
// A2A agent card at /.well-known/agent-card.json.

export async function checkA2a(pageUrl, ctx) {
  let target;
  try {
    const url = new URL(pageUrl);
    target = url.pathname === "/.well-known/agent-card.json"
      ? url
      : new URL("/.well-known/agent-card.json", url.origin);
  } catch {
    return { outcome: "blocked", failureCodes: ["ssrf_blocked"], reasons: ["invalid_url"] };
  }
  const res = await ctx.request(target, { method: "GET", headers: { Accept: "application/json" } });
  if (!res.ok) {
    if (res.code === "ssrf_blocked") return { outcome: "blocked", failureCodes: ["ssrf_blocked"], reasons: ["a2a_blocked"] };
    return { outcome: "unreachable", failureCodes: [], reasons: ["a2a_unreachable"] };
  }
  const body = ctx.parseJson(res);
  const ok = res.statusCode === 200
    && body
    && typeof body.name === "string"
    && body.name.length > 0
    && (typeof body.url === "string" || (body.supportedInterfaces && typeof body.supportedInterfaces === "object"))
    && Array.isArray(body.skills);
  return {
    outcome: "http",
    failureCodes: ok ? [] : ["a2a_invalid_or_missing_card"],
    reasons: ok ? [] : ["a2a_card"],
    metrics: { agentCardOk: ok ? 1 : 0, statusCode: res.statusCode },
  };
}
