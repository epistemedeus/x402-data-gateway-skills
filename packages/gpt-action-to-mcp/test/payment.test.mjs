import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import test from "node:test";
import { buildChallenge, parsePrice, HEADER_BUDGET } from "../src/payment.mjs";
import { convertOpenApi } from "../src/convert.mjs";

const PAY_TO = "0x1111111111111111111111111111111111111111";
const SPEC = '{"openapi":"3.1.0","info":{"title":"Pay","version":"1.0.0"},"paths":{"/ping":{"get":{"operationId":"ping","responses":{"200":{"description":"ok"}}}}}}';

test("prices stay inside 0.01 USD through 349 USD", () => {
  assert.equal(parsePrice("0.01").atomic, "10000");
  assert.equal(parsePrice("349").atomic, "349000000");
  assert.equal(parsePrice("49").atomic, "49000000");
  for (const bad of ["0", "0.009", "349.01", "-1", "1e2", "0.0000001", "350"]) {
    assert.throws(() => parsePrice(bad), bad);
  }
});

test("challenge fits the header budget and passes the bazaar check", () => {
  const built = buildChallenge({
    amount: "0.01",
    payTo: PAY_TO,
    publicUrl: "https://example.com/mcp",
    toolName: "ping",
    mpp: true,
    mppNetwork: "tempo:1",
  });
  assert.ok(built.lineBytes <= HEADER_BUDGET);
  assert.equal(built.header.includes("\n"), false);
  const wide = buildChallenge({
    amount: "349",
    payTo: PAY_TO,
    publicUrl: "https://example.com/mcp",
    toolName: "ping",
    description: "A".repeat(400),
    tags: ["action", "action", "one", "two", "three", "four", "five", "six"],
  });
  assert.ok(wide.lineBytes <= HEADER_BUDGET);
  assert.equal(wide.challenge.resource.tags.length <= 5, true);
  const root = execFileSync("git", ["rev-parse", "--show-toplevel"], { encoding: "utf8" }).trim();
  const probe = `
import json, sys
sys.path.insert(0, sys.argv[1])
from x402_bazaar_check import lint_document, decode_payment_required
doc = decode_payment_required(sys.argv[2])
findings = []
lint_document(doc, sys.argv[3], findings)
errors = [item for item in findings if item.get("severity") == "error"]
json.dump({"errors": errors}, sys.stdout)
`;
  const raw = execFileSync("python3", ["-c", probe, `${root}/actions/x402-bazaar-check`, built.header, "https://example.com/mcp"], {
    encoding: "utf8",
  });
  const parsed = JSON.parse(raw);
  assert.deepEqual(parsed.errors, []);
  assert.throws(() => buildChallenge({ amount: "0.01", payTo: PAY_TO, publicUrl: "https://example.com/mcp", mpp: true }));
});

test("manifest payment omits the destination", () => {
  const bundle = convertOpenApi(SPEC, {
    price: "0.01",
    mpp: true,
    mppNetwork: "tempo:1",
    conformanceReceipt: "https://example.com/receipts/1",
  });
  assert.equal(Object.hasOwn(bundle.manifest.payment, "payTo"), false);
  assert.equal(bundle.manifestJson.includes("payTo"), false);
  assert.equal(bundle.cardJson.includes("receipts/1"), true);
  assert.equal(bundle.cardJson.includes("sellerPull"), true);
  assert.equal(bundle.skill.includes("0.01"), false);
  assert.throws(() => convertOpenApi(SPEC, { conformanceReceipt: "http://127.0.0.1/receipt" }));
  assert.throws(() => convertOpenApi(SPEC, { baseUrl: "http://198.18.0.1/" }));
});
