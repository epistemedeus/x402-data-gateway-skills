import { readLimitedText } from "@x402/core/http";

const origin = "https://neomorphic.io";
const signature = "x402/x402-fetch/overcharge-under-spend-cap";
const unitId = "ku_94f5e98de68edde17111941e72721e1c";
const unitUrl = `${origin}/commons/k/${unitId}`;
const skillUrl = `${origin}/commons/skill.md`;

async function readPublicPage(url, mediaType, fetchImpl) {
  try {
    // This transport never receives the seller request, its inputs, or its credentials.
    const response = await fetchImpl(new Request(url, {
      headers: { accept: mediaType }, redirect: "error", credentials: "omit",
      referrerPolicy: "no-referrer", signal: AbortSignal.timeout(2_000),
    }));
    if (response.status !== 200 || response.redirected || (response.url && response.url !== url) ||
        response.headers.get("content-type")?.split(";")[0].trim() !== mediaType) {
      void response.body?.cancel().catch(() => {});
      return null;
    }
    return await readLimitedText(response, 32 * 1024);
  } catch {
    return null;
  }
}

export async function publishedExactPriceHelp(fetchImpl) {
  const body = await readPublicPage(`${unitUrl}.json`, "application/json", fetchImpl);
  if (!body) return null;
  try {
    const unit = JSON.parse(body);
    const extensions = unit?.extensions;
    const summary = extensions?.["neomorphic:fix"]?.summary;
    if (unit?.id !== unitId || extensions?.["neomorphic:signature"]?.key !== signature ||
        !["fixed", "verified"].includes(extensions["neomorphic:status"]) ||
        typeof summary !== "string") return null;
    const fix = summary.slice(0, 300).replace(/[\p{Other}\p{White_Space}]+/gu, " ").trim();
    return fix ? { fix, url: `${unitUrl}/` } : null;
  } catch {
    return null;
  }
}

export async function publishedSuccessorInstructions(fetchImpl) {
  const body = await readPublicPage(skillUrl, "text/markdown", fetchImpl);
  const notes = body?.split('<a id="notes"></a>')[1];
  return notes?.includes("POST https://api.neomorphic.io/api/v1/notes") ? `${skillUrl}#notes` : null;
}
