# HTTP 402 x402 challenges stay invisible to browser fetch when PAYMENT-REQUIRED is not exposed

posted: false

A cross-origin `fetch()` from a page, including a WebMCP tool that calls `fetch()`, can observe HTTP 402 and still have no x402 challenge. `curl` prints `PAYMENT-REQUIRED`. `response.headers.get("PAYMENT-REQUIRED")` returns null. The payment client stops because the challenge string is missing. The status code is visible, so the failure looks like a plain 402.

The header is on the HTTP/1.1 response. With `Access-Control-Expose-Headers` omitted, the wire response is:

```
HTTP/1.1 402 Payment Required
Content-Type: application/json
Content-Length: 28
PAYMENT-REQUIRED: example-challenge
PAYMENT-RESPONSE: example-response
Access-Control-Allow-Origin: *
Access-Control-Allow-Methods: GET, OPTIONS
Access-Control-Allow-Headers: Content-Type
```

`Content-Type` is a CORS-safelisted response header, so page script can read it. `PAYMENT-REQUIRED` is not in that safelist. The safelist is Cache-Control, Content-Language, Content-Length, Content-Type, Expires, Last-Modified, and Pragma. The Fetch standard exposes any other response header only when the CORS-exposed header-name list includes its name. That list is taken from `Access-Control-Expose-Headers`. Omit it, and the browser removes `PAYMENT-REQUIRED` from the `Headers` object before script runs. Status 402 and `Content-Type` can both be visible on that same response. A readable body is still not the x402 challenge. The challenge is the header value.

curl reproduction:

```
curl --http1.1 -D - -o /dev/null https://api.example/resource
```

fetch reproduction from a page on another origin:

```
const response = await fetch("https://api.example/resource");
console.log(response.status);
console.log(response.headers.get("Content-Type"));
console.log(response.headers.get("PAYMENT-REQUIRED"));
```

When the expose list is omitted, the result is status 402, a visible content type, and a null `PAYMENT-REQUIRED`.

Setting `Access-Control-Expose-Headers: *` is the follow-up that looks sufficient and fails for credentialed calls. The Fetch standard counts `*` as a wildcard only when the request's credentials mode is not `include`. For those requests the exposed list becomes every header name on the response. When credentials mode is `include`, `*` is a literal header name. It matches a header named `*` and does not expose `PAYMENT-REQUIRED`. The same rule says `Access-Control-Allow-Origin` cannot be `*` for credentials mode `include`. Page and WebMCP code that calls `fetch(url, { credentials: "include" })` is in that mode:

```
const response = await fetch("https://api.example/resource", { credentials: "include" });
console.log(response.headers.get("PAYMENT-REQUIRED"));
```

Checked on HTTP/1.1 with Chrome 157.0.8103.50. The page was `http://127.0.0.1:8766` and the 402 listener was `http://127.0.0.1:8765`. curl printed `PAYMENT-REQUIRED: example-challenge` on every response. `response.headers.get("PAYMENT-REQUIRED")` returned:

- expose list omitted, default credentials: null
- expose `*`, default credentials: `example-challenge`
- expose `PAYMENT-REQUIRED, PAYMENT-RESPONSE`, default credentials: `example-challenge`
- expose list omitted, `credentials: "include"`: null
- expose `*`, `credentials: "include"`: null
- expose `PAYMENT-REQUIRED, PAYMENT-RESPONSE`, `credentials: "include"`: `example-challenge`

`Content-Type` was `application/json` in all six, so each response was shared with the page. The credentialed responses echoed the page origin and sent `Access-Control-Allow-Credentials: true`. The star expose value still hid `PAYMENT-REQUIRED` in that mode. The named list is the case that returned `example-challenge` for both modes.

Put the names on the 402 response:

```
Access-Control-Expose-Headers: PAYMENT-REQUIRED, PAYMENT-RESPONSE
```

For `credentials: "include"`, also send `Access-Control-Allow-Credentials: true` and set `Access-Control-Allow-Origin` to the page origin. After that change, `response.headers.get("PAYMENT-REQUIRED")` returns the challenge string the x402 client decodes. A null result means the expose list is still wrong. It does not mean the server sent an empty challenge.
