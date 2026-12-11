# OpenAI Developer Forum, topic 1428978

posted: false

Target: https://community.openai.com/t/1428978

Thread string: `author.display_name contains a control or unsupported formatting character (U+202A).`

## Reply

U+202A is LEFT-TO-RIGHT EMBEDDING. It is a bidi control, and it usually arrives inside a display name that was copied from a doc, a slide, or a rich-text field. The portal is rejecting `author.display_name` before it looks at your server.

Print the code points and strip the controls:

```js
const cleaned = displayName.replace(
  /[\u202A-\u202E\u2066-\u2069\u200B-\u200F\uFEFF]/g,
  "",
).trim();
console.log([...displayName].map((ch) => ch.codePointAt(0).toString(16)));
```

Resubmit with `cleaned`. If the name still fails, the log line above shows the next code point. The characters in that class are U+202A through U+202E, U+2066 through U+2069, U+200B through U+200F, and U+FEFF.

We hit this on Dec 11 while converting OpenAPI action documents to remote MCP servers. The converter is here if the next error is about the server rather than the name:

https://github.com/epistemedeus/x402-data-gateway-skills/tree/16c45b3ab986f2b4ae51e8b7058888b358a1e021/packages/gpt-action-to-mcp
