import path from "node:path";
import { pathToFileURL } from "node:url";
import { describe, expect, it } from "vitest";

const root = process.env.A2A_JS_ROOT ?? "/tmp/upstream/a2a-js";
const signatureUrl = pathToFileURL(path.join(root, "src/signature.ts")).href;
const { canonicalizeAgentCard } = await import(signatureUrl);

const SPEC_EXAMPLE =
  '{"capabilities":{"pushNotifications":false,"streaming":false},"defaultInputModes":["text/plain"],"defaultOutputModes":["text/plain"],"description":"An example agent that echoes messages.","name":"Example Agent","skills":[{"description":"Echoes the input.","id":"echo","name":"Echo","tags":["echo"]}],"supportedInterfaces":[{"protocolBinding":"JSONRPC","protocolVersion":"1.0","url":"https://example.com/a2a/v1"}],"version":"1.0.0"}';

const exampleCard = {
  name: "Example Agent",
  description: "An example agent that echoes messages.",
  supportedInterfaces: [
    {
      url: "https://example.com/a2a/v1",
      protocolBinding: "JSONRPC",
      protocolVersion: "1.0",
    },
  ],
  version: "1.0.0",
  capabilities: { streaming: false, pushNotifications: false, extensions: [] },
  defaultInputModes: ["text/plain"],
  defaultOutputModes: ["text/plain"],
  skills: [{ id: "echo", name: "Echo", description: "Echoes the input.", tags: ["echo"] }],
};

describe("a2a-js canonicalizeAgentCard on current main", () => {
  it("matches the non-empty worked example in spec section 8.4.1", () => {
    expect(canonicalizeAgentCard(exampleCard)).toBe(SPEC_EXAMPLE);
  });

  it("keeps REQUIRED empty description and skills (spec rule 1, issue 2122)", () => {
    const canonical = canonicalizeAgentCard({
      name: "N",
      description: "",
      version: "1.0.0",
      skills: [],
      defaultInputModes: ["text/plain"],
      defaultOutputModes: ["text/plain"],
      supportedInterfaces: [
        {
          url: "https://example.com/a2a/v1",
          protocolBinding: "JSONRPC",
          protocolVersion: "1.0",
        },
      ],
      capabilities: { streaming: false, pushNotifications: false, extensions: [] },
    });
    const parsed = JSON.parse(canonical) as { description?: string; skills?: unknown[] };
    expect(parsed.description).toBe("");
    expect(parsed.skills).toEqual([]);
  });
});
