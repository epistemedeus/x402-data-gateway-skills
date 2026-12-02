# AUTH

Machine-readable self-onboarding for this API. An agent reads this file and obtains its own credential. No sales call is part of the flow.

Replace every `{{PLACEHOLDER}}` before publishing. This file does not contain a credential, a price, or a payee.

## Placeholders

- `{{ORIGIN}}`: HTTPS origin of this API.
- `{{REGISTER_PATH}}`: path that accepts an anonymous agent registration.
- `{{TOKEN_PATH}}`: path that exchanges a registration for an access token.
- `{{PROTECTED_RESOURCE_METADATA_PATH}}`: protected resource metadata path (RFC 9728).
- `{{AUTHORIZATION_SERVER_METADATA_PATH}}`: authorization server metadata path (RFC 8414).

RFC 9728: https://www.rfc-editor.org/info/rfc9728

RFC 8414: https://www.rfc-editor.org/info/rfc8414

## Flow

1. Call the API without a credential.
2. If the response is HTTP 401, read `WWW-Authenticate` and the protected resource metadata.
3. POST `{{ORIGIN}}{{REGISTER_PATH}}` with a JSON body `{"grant":"anonymous"}`. Store only the credential that response returns.
4. When the metadata requires an access token, exchange the stored credential at `{{ORIGIN}}{{TOKEN_PATH}}`.
5. Send `Authorization: Bearer` and the access token on later calls. The token value is not written in this file.

## Machine record

```json
{
  "salesCall": false,
  "grant": "anonymous",
  "origin": "{{ORIGIN}}",
  "protectedResourceMetadata": "{{ORIGIN}}{{PROTECTED_RESOURCE_METADATA_PATH}}",
  "authorizationServerMetadata": "{{ORIGIN}}{{AUTHORIZATION_SERVER_METADATA_PATH}}",
  "register": "{{ORIGIN}}{{REGISTER_PATH}}",
  "token": "{{ORIGIN}}{{TOKEN_PATH}}",
  "authorizationHeader": "Authorization: Bearer"
}
```

Payment rules are in `BILLING.md`. Header budget for those rules is checked by the x402 wire watch step in `README.md`.
