export const FIX_SNIPPETS = {
  express: `app.use((req, res, next) => {
  res.setHeader('Access-Control-Expose-Headers', 'PAYMENT-REQUIRED, PAYMENT-RESPONSE');
  next();
});`,
  cloudflare: `export default {
  async fetch(request) {
    const response = await fetch(request);
    const headers = new Headers(response.headers);
    headers.set('Access-Control-Expose-Headers', 'PAYMENT-REQUIRED, PAYMENT-RESPONSE');
    return new Response(response.body, { status: response.status, headers });
  },
};`,
  nginx: 'add_header Access-Control-Expose-Headers "PAYMENT-REQUIRED, PAYMENT-RESPONSE" always;',
  aiCatalog: `{
  "specVersion": "0.9",
  "host": { "displayName": "Example" },
  "entries": [
    { "identifier": "example.mcp", "type": "mcp", "url": "https://example.com/mcp" }
  ]
}`,
  serverCard: `{
  "name": "Example",
  "url": "https://example.com/mcp",
  "tools": [
    {
      "name": "search",
      "annotations": { "readOnlyHint": true, "destructiveHint": false }
    }
  ]
}`,
  repairUrl: 'https://samedaydesk.com',
  labUrl: 'https://neomorphic.io/lab/wire-check',
};

export function fixesFor(failures) {
  return {
    ...FIX_SNIPPETS,
    apply: failures,
    repairNote: 'SameDayDesk repair tiers are $149, $249, $349, $499, and $999: https://samedaydesk.com',
  };
}
