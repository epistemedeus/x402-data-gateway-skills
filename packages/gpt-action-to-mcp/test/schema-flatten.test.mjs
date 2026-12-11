import assert from "node:assert/strict";
import test from "node:test";
import { convertOpenApi } from "../src/convert.mjs";
import { flattenSchema } from "../src/schema-flatten.mjs";

const DOC = {
  openapi: "3.1.0",
  info: { title: "Flat", version: "1.0.0" },
  components: {
    schemas: {
      Pet: {
        type: "object",
        required: ["id"],
        properties: { id: { type: "string" }, name: { type: "string" } },
      },
      Node: {
        type: "object",
        properties: { child: { $ref: "#/components/schemas/Node" } },
      },
    },
    parameters: {
      Limit: { name: "limit", in: "query", schema: { type: "integer" } },
    },
  },
  paths: {
    "/pets": {
      post: {
        operationId: "makePet",
        requestBody: {
          required: true,
          content: {
            "application/json": {
              schema: {
                allOf: [
                  { $ref: "#/components/schemas/Pet" },
                  { type: "object", required: ["tag"], properties: { tag: { type: "string" } } },
                ],
              },
            },
          },
        },
        responses: { 200: { description: "ok" } },
      },
    },
    "/search": {
      post: {
        operationId: "searchPet",
        parameters: [{ $ref: "#/components/parameters/Limit" }],
        requestBody: {
          content: {
            "application/json": {
              schema: {
                discriminator: { propertyName: "kind" },
                oneOf: [
                  { type: "object", required: ["kind", "a"], properties: { kind: { type: "string" }, a: { type: "string" } } },
                  { type: "object", required: ["kind"], properties: { kind: { type: "string" }, b: { type: "number" } } },
                ],
              },
            },
          },
        },
        responses: { 200: { description: "ok" } },
      },
    },
  },
};

test("internal refs and allOf flatten into one object", () => {
  const bundle = convertOpenApi(JSON.stringify(DOC));
  const make = bundle.manifest.tools.find((tool) => tool.name === "makePet");
  const body = make.inputSchema.properties.body;
  assert.equal(body.type, "object");
  assert.equal(body.allOf, undefined);
  assert.equal(body.properties.id.type, "string");
  assert.equal(body.properties.tag.type, "string");
  assert.deepEqual(body.required, ["id", "tag"]);
  assert.equal(body.additionalProperties, false);
  const search = bundle.manifest.tools.find((tool) => tool.name === "searchPet");
  assert.equal(search.inputSchema.properties.limit.type, "integer");
  const union = search.inputSchema.properties.body;
  assert.equal(union.oneOf, undefined);
  assert.equal(union.properties.a.type, "string");
  assert.equal(union.properties.b.type, "number");
  assert.deepEqual(union.required, ["kind"]);
  assert.match(union.description, /Discriminator property: kind/);
  assert.equal(bundle.manifest.warnings.some((item) => item.code === "schema-composition" && item.normalized === true), true);
});

test("cycles and external refs stop without a fetch", () => {
  const cycled = flattenSchema({ $ref: "#/components/schemas/Node" }, DOC);
  assert.equal(cycled.schema.properties.child.description, "Recursive reference omitted.");
  assert.equal(cycled.warnings.some((item) => item.code === "schema-cycle-broken"), true);
  const remote = {
    openapi: "3.1.0",
    paths: {},
    components: { schemas: { Remote: { $ref: "https://127.0.0.1/secret.json" } } },
  };
  const refused = flattenSchema({ $ref: "https://127.0.0.1/secret.json" }, remote);
  assert.equal(refused.schema.description, "External reference refused.");
  assert.equal(JSON.stringify(refused).includes("127.0.0.1"), false);
  assert.equal(refused.warnings[0].code, "external-ref-refused");
  const fileRef = flattenSchema({ $ref: "file:///tmp/schema.json" }, remote);
  assert.equal(fileRef.warnings[0].code, "external-ref-refused");
  let chain = { type: "string" };
  for (let i = 0; i < 20; i += 1) chain = { type: "object", properties: { next: chain } };
  const capped = flattenSchema(chain, {});
  assert.equal(JSON.stringify(capped.schema).includes("Schema depth cap reached."), true);
});

test("primitive unions merge enums", () => {
  const flat = flattenSchema({
    anyOf: [
      { type: "string", enum: ["a", "b"] },
      { type: "string", enum: ["b", "c"] },
    ],
  }, {});
  assert.deepEqual(flat.schema.enum, ["a", "b", "c"]);
  assert.equal(flat.schema.anyOf, undefined);
});
