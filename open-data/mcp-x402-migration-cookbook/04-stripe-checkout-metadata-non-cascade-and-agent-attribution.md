# Stripe Checkout metadata and agent attribution

Queries this page answers: Stripe Checkout `metadata` does not cascade, `payment_intent_data.metadata`, `subscription_data.metadata`, RFC 9421 `Signature-Agent`, dictionary and quoted-string forms, nine official bot CIDR and SAIL feeds.

Checkout Session `metadata` stays on the session. The PaymentIntent, the Subscription, and the Invoice do not inherit it. A join that reads only the charge will miss the keys you set on the session.

## Copy the same map onto each object

Stripe metadata values are strings. Stay inside Stripe's limits: 50 keys, key names up to 40 characters, values up to 500 characters.

```js
const metadata = {
  source: "chatgpt.com",
  ref: "mcp",
};

const session = await stripe.checkout.sessions.create({
  mode: "subscription",
  line_items: [{ price: priceId, quantity: 1 }],
  success_url: successUrl,
  cancel_url: cancelUrl,
  metadata,
  subscription_data: { metadata },
  payment_intent_data: { metadata },
  invoice_creation: { invoice_data: { metadata } },
});
```

Which object Stripe creates depends on `mode`:

| mode | Also set |
| --- | --- |
| `payment` | `payment_intent_data.metadata` |
| `subscription` | `subscription_data.metadata` |
| `payment` with `invoice_creation` | `invoice_creation.invoice_data.metadata` |

Set both `payment_intent_data` and `subscription_data` when the session can land on either path. Setting only `metadata` leaves the downstream object empty. Read the keys back from the PaymentIntent or Subscription when you reconcile, and from the session when you only have the session id.

Keep operational ids (order id, price id) in your own columns. The metadata map is the allowlist you are willing to store on Stripe. Do not put an email address, a raw IP, or a full wallet into it.

## RFC 9421 Web Bot Auth, both header forms

There is no single header shape across vendors. IETF draft `draft-ietf-webbotauth-httpsig-protocol-01` uses an RFC 8941 dictionary. OpenAI's documented cloud browser sends a bare quoted string. A dictionary-only parser drops the quoted form, and a quoted-string-only parser drops the dictionary.

```http
Signature-Agent: g="https://agent.bot.goog"
Signature-Agent: "https://chatgpt.com"
```

Verify in this order:

1. If `Signature-Agent` is present, verify the RFC 9421 signature. Accept both the dictionary form and the legacy quoted string. Fetch the directory URL with redirects off. Require `tag="web-bot-auth"`. Check `created` and `expires`. Verify against the live Ed25519 keys. Reject any JWK that contains a private `d` field. An unverified header is not a bot identity.
2. If there is no valid signature, match the TCP source, in memory, against the official CIDR feed for that vendor. Discard the raw IP after the match.
3. A User-Agent string alone is `ua_only`. It is not a verified bot.

Directories that were live on 4 December 2026:

- `https://chatgpt.com/.well-known/http-message-signatures-directory` (3 Ed25519 keys, 43-character thumbprint `kid`s)
- `https://agent.bot.goog/.well-known/http-message-signatures-directory` (5 Ed25519 keys, short `kid`s)

The same day, `/.well-known/http-message-signatures-directory` returned HTTP 404 on `openai.com`, `claude.ai`, `www.anthropic.com`, and `www.perplexity.ai`. Re-fetch before you treat a 404 as permanent.

Apache-2.0 `cloudflare/web-bot-auth` already implements the dual-form Ed25519 check. Use it instead of a one-off parser.

## Nine official CIDR and SAIL feeds

Prefix counts were read on 4 December 2026, when each URL returned HTTP 200. Re-fetch the JSON. Do not ship these counts as a current allowlist.

| Feed | URL | Read on 4 Dec 2026 |
| --- | --- | --- |
| OpenAI SearchBot | `https://openai.com/searchbot.json` | 39 IPv4 |
| OpenAI ChatGPT-User | `https://openai.com/chatgpt-user.json` | 366 IPv4, served as `application/octet-stream`, parse as JSON |
| OpenAI GPTBot | `https://openai.com/gptbot.json` | 18 IPv4 |
| Anthropic crawlers | `https://claude.com/crawling/bots.json` | 14 IPv4 shared by `ClaudeBot`, `Claude-User`, and `Claude-SearchBot` |
| Anthropic Claude-Agent SAIL | `https://claude.com/.well-known/sail` | HTTP 200, 738 bytes, cites `draft-kelley-webbotauth-sail-00` |
| PerplexityBot | `https://www.perplexity.ai/perplexitybot.json` | 21 IPv4 |
| Perplexity-User | `https://www.perplexity.ai/perplexity-user.json` | 10 IPv4 |
| Google common crawlers | `https://developers.google.com/static/crawling/ipranges/common-crawlers.json` | 170 IPv4 and 147 IPv6 |
| Google user-triggered agents | `https://developers.google.com/static/crawling/ipranges/user-triggered-agents.json` | 12 IPv4 and 8 IPv6 for `Google-Agent` |

The Anthropic CIDR proves the organization. The User-Agent token splits `ClaudeBot`, `Claude-User`, and `Claude-SearchBot`. Googlebot still wants reverse DNS (`crawl-*.googlebot.com`) after the CIDR match. The legacy `googlebot.json` URL redirected. Use the two `developers.google.com` URLs in the table.

Match in memory. Store the vendor enum (`openai`, `anthropic`, `perplexity`, `google`) and the class (`search`, `user`, `training`, `agent`). Drop the IP before you write the row.

## What to store on the session

A practical allowlist, all strings:

- `bot_vendor` and `bot_class` from the CIDR or SAIL match
- `signature_agent` set to the verified directory URL, and only after the signature check
- `referer_host`, hostname only
- your own `ref` or hop id, if you minted it

That map is the one you copy onto `metadata`, `payment_intent_data.metadata`, and `subscription_data.metadata`.

Further reading: <https://neomorphic.io/lab/> and <https://samedaydesk.com/>.
