import { cleanText } from "./text.mjs";

export function buildFallbackTool(doc) {
  const info = doc && doc.info && typeof doc.info === "object" ? doc.info : {};
  const title = cleanText(info.title || "Service", 80) || "Service";
  const version = cleanText(typeof info.version === "string" ? info.version : "", 40);
  const summary = cleanText(typeof info.description === "string" ? info.description : "", 300);
  const paths = doc && doc.paths && typeof doc.paths === "object" && !Array.isArray(doc.paths)
    ? Object.keys(doc.paths).slice(0, 64)
    : [];
  const lines = [
    `Service: ${title}`,
    version ? `Version: ${version}` : "",
    summary ? `Summary: ${summary}` : "",
    "Paths:",
    ...(paths.length ? paths.map((path) => `- ${cleanText(path, 120)}`) : ["- none"]),
  ].filter(Boolean);
  return {
    name: "describe_service",
    title: "Describe service",
    description: "Describe this service and its paths.",
    method: "get",
    path: "/",
    origin: null,
    parameters: [],
    inputSchema: {
      type: "object",
      properties: {},
      required: [],
      additionalProperties: false,
    },
    annotations: {
      title: "Describe service",
      readOnlyHint: true,
      destructiveHint: false,
      idempotentHint: true,
      openWorldHint: false,
    },
    localResult: lines.join("\n").slice(0, 2000),
    auth: { anyOf: [] },
  };
}
