// Tempo MPP challenge and OpenAPI 3.1 payment offers for MPPScan.

function fail(code) {
  const error = new Error(code);
  error.code = code;
  throw error;
}

function headerParam(value) {
  const text = String(value ?? "");
  if (text.length === 0 || text.length > 8000 || /["\\\r\n,\s]/.test(text)) fail("mpp_param");
  return text;
}

function descriptionText(value) {
  const text = String(value ?? "");
  if (text.length === 0 || text.length > 8000 || /[\u0000-\u001f\u007f]/.test(text)) fail("mpp_param");
  return text;
}

export function buildOffer(route) {
  return {
    amount: headerParam(route.amount),
    currency: headerParam(route.currency || "usd"),
    description: descriptionText(route.description || "Paid agent response"),
    intent: headerParam(route.intent || "charge"),
    method: headerParam(route.paymentMethod || "tempo"),
  };
}

export function buildMppChallenge(offer) {
  const fields = buildOffer(offer);
  return `Payment realm="${headerParam(offer.realm)}", method="${fields.method}", intent="${fields.intent}", amount="${fields.amount}", currency="${fields.currency}"`;
}

function operationId(route) {
  const slug = String(route.path || "paid").replace(/[^A-Za-z0-9]+/g, "_").replace(/^_|_$/g, "") || "paid";
  return `${slug}_${String(route.method || "GET").toLowerCase()}`;
}

export function buildOpenApiDocument(config) {
  const paths = {};
  for (const route of config.routes || []) {
    const method = String(route.method || "GET").toLowerCase();
    const pathItem = paths[route.path] || {};
    pathItem[method] = {
      operationId: operationId(route),
      responses: {
        "200": { description: "Paid response" },
        "402": { description: "Payment required" },
      },
      "x-payment-info": { offers: [buildOffer(route)] },
    };
    paths[route.path] = pathItem;
  }
  return {
    openapi: "3.1.0",
    info: {
      title: config.displayName || config.title || "Agent rail",
      version: "0.1.0",
    },
    paths,
  };
}
