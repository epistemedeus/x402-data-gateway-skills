# Wave 10 verification

Recorded 2026-12-03 on the Cursor VM. Every probe was an unpaid HTTP GET. No registry publish request was sent. `paid` is false on every CLI report. `publishCalled` is false on every CLI report.

Base commit before these files: `cb1ffc7c3968b52cce15b1a39a944f93e7d6a01a` (`origin/main`).

## Unit tests

```
python3 -m unittest tests.test_mcp_registry_lint
```

Result:

```
Ran 15 tests in 1.616s
OK
```

Failures: 0. Errors: 0. The 15 tests are the methods in `tests/test_mcp_registry_lint.py`. They cover local `server.json` rules, remote transport URLs, registry `isLatest` rows, Glama server and connector documents, an unpaid 402 `extensions.bazaar` body, CLI exit codes, GitHub output, and the starter templates.

`tests/skills-validation.test.mjs` still expects 24 skill directories. It was not edited. Running that one test on this branch reports `25 !== 24` because `skills/mcp-registry-lint/` was added. `tests/samedaydesk-antigravity.test.mjs` and `tests/received-useful-work-export.test.mjs` also still encode the previous skill inventory. Those files are left unchanged so this branch does not overlap open pull request 42.

## Live registry list

```
curl -sS -D /tmp/wave10-smoke/registry.headers -o /tmp/wave10-smoke/registry.body \
  -A "mcp-registry-lint/0.1.0 (unpaid read-only; contact@neomorphic.io)" \
  "https://registry.modelcontextprotocol.io/v0/servers?limit=10"
```

Exit 0. Response date `Thu, 03 Dec 2026 01:02:55 GMT`. Status line `HTTP/2 200`. Content-Type `application/json`. Body 6536 bytes. SHA-256 `bf4e0aaa2c601914baf75d639fd6a59880eae2a9c7c8d2c35a431b8fa20aa265`.

`metadata` was `{"nextCursor": "ac.tandem/docs-mcp:0.3.1", "count": 10}`. Of the 10 `servers` rows, `isLatest` was true on 4 and false on 6. None were missing. Fields below are `server.name`, `server.version`, official `status`, and official `isLatest`:

- `ac.compare/air-conditioners` 1.0.0 active false
- `ac.compare/air-conditioners` 1.1.0 active true
- `ac.inference.sh/mcp` 1.0.0 active false
- `ac.inference.sh/mcp` 1.0.1 active false
- `ac.inference.sh/mcp` 2.0.0 active false
- `ac.inference.sh/mcp` 2.0.1 active true
- `ac.mizan/registry` 1.2.0 active true
- `ac.snag/snag` 1.0.0 active true
- `ac.tandem/docs-mcp` 0.3.0 active false
- `ac.tandem/docs-mcp` 0.3.1 active false

A second unpaid GET, `https://registry.modelcontextprotocol.io/v0/servers?limit=30`, at `Thu, 03 Dec 2026 01:03:46 GMT` returned HTTP 200, Content-Type `application/json`, 21802 bytes, SHA-256 `eb3afb6e7cbda13916dbbb0a5c6f9636d70aa1b78d20681d8254386340d5ecce`. `metadata.count` was 30 and the body had 30 servers. `isLatest` was false on 12 rows and true on 18. None were missing.

## Live commons catalog

```
curl -sS -D /tmp/wave10-smoke/units.headers -o /tmp/wave10-smoke/units.body \
  -A "mcp-registry-lint/0.1.0 (unpaid read-only; contact@neomorphic.io)" \
  "https://neomorphic.io/commons/units.json"
```

Exit 0. Response date `Thu, 03 Dec 2026 01:02:55 GMT`. Status line `HTTP/2 200`. Content-Type `application/json; charset=UTF-8`. `last-modified` `Thu, 03 Dec 2026 01:00:16 GMT`. Body 849489 bytes. SHA-256 `498caf5d53f8816a9cb8baa5f3058cd736c96b4c6bb08acb9309a01475aeb546`.

The JSON object has one key, `data`, with 260 records. These ids were present:

- `ku_89a06350f355f07bad884141d458b731`
- `ku_3f369a9b46ffa56bd9c0417301f82da3`
- `ku_ca49df7cd81e756e44d5c633afb16b37`
- `ku_8556228b64073fd71a3b676c2ae46d67`
- `ku_50ce4a2cdf4223f7e21ab047198fefb2`
- `ku_d878445809acb1b7727c639524ba261d`

Separate non-following GETs of the failure-citation URLs returned HTTP 200 for `https://neomorphic.io/commons/units.json`, `https://neomorphic.io/lab/`, `https://samedaydesk.com/start.md`, and `https://ein.llc/skill.md`. `https://docs.cdp.coinbase.com/x402/bazaar` returned HTTP 308 to `/x402/buyer/discover-services`. A non-following GET of `https://registry.modelcontextprotocol.io/v0.1/publish` returned HTTP 404, and the same for `https://registry.modelcontextprotocol.io/v0/publish`. This checker does not call either publish URL.

## CLI smoke

Template files, no network:

```
python3 actions/mcp-registry-lint/mcp_registry_lint.py \
  --server-json templates/mcp-registry/server.json \
  --glama templates/mcp-registry/glama.json \
  --no-registry --no-units --json
```

Exit 0. Stdout:

```json
{
  "calls": [],
  "checker": "mcp-registry-lint",
  "contact": "contact@neomorphic.io",
  "errorCount": 0,
  "findings": [],
  "glama": {
    "claimPresent": false,
    "maintainerCount": 1,
    "mode": "server",
    "schema": "https://glama.ai/mcp/schemas/server.json",
    "source": "templates/mcp-registry/glama.json"
  },
  "method": "GET",
  "ok": true,
  "paid": false,
  "publishCalled": false,
  "publishMethod": "POST",
  "registry": null,
  "server": {
    "name": "io.github.YOUR-GITHUB-USERNAME/YOUR-SERVER-NAME",
    "packageCount": 1,
    "parsed": true,
    "remoteCount": null,
    "source": "templates/mcp-registry/server.json",
    "version": "0.1.0"
  },
  "strict": false,
  "version": "0.1.0",
  "warningCount": 0,
  "x402": null
}
```

Live search for a name from the limit=10 page:

```
python3 actions/mcp-registry-lint/mcp_registry_lint.py \
  --name 'ac.compare/air-conditioners' \
  --no-units --json --timeout 30
```

Exit 0. One GET returned HTTP 200. One of two exact-name rows had `isLatest` false. Stdout:

```json
{
  "calls": [
    {
      "finalUrl": "https://registry.modelcontextprotocol.io/v0/servers?search=ac.compare%2Fair-conditioners&limit=100",
      "httpMethod": "GET",
      "httpStatus": 200,
      "url": "https://registry.modelcontextprotocol.io/v0/servers?search=ac.compare%2Fair-conditioners&limit=100"
    }
  ],
  "checker": "mcp-registry-lint",
  "contact": "contact@neomorphic.io",
  "errorCount": 0,
  "findings": [
    {
      "code": "stale_registry_duplicate",
      "message": "Registry search returned ac.compare/air-conditioners version 1.0.0 with isLatest false. GET /v0/servers returns superseded versions unless version=latest is set. This row is a stale duplicate.",
      "remediation": "Remediation: compare this finding with https://neomorphic.io/commons/units.json. Lab index: https://neomorphic.io/lab/. Escalation: https://samedaydesk.com/start.md and https://ein.llc/skill.md. No commons unit id was matched to this finding. No id was invented.",
      "severity": "warning",
      "spec": [
        "https://github.com/modelcontextprotocol/registry/blob/main/docs/reference/api/openapi.yaml",
        "https://registry.modelcontextprotocol.io/v0/servers"
      ],
      "unit": null
    }
  ],
  "glama": null,
  "method": "GET",
  "ok": true,
  "paid": false,
  "publishCalled": false,
  "publishMethod": "POST",
  "registry": {
    "fetched": true,
    "isLatestFalse": 1,
    "isLatestMissing": 0,
    "isLatestTrue": 1,
    "matched": 2,
    "pages": 1,
    "requestUrl": "https://registry.modelcontextprotocol.io/v0/servers?search=ac.compare%2Fair-conditioners&limit=100",
    "searchedName": "ac.compare/air-conditioners",
    "versions": [
      {
        "isLatest": false,
        "status": "active",
        "version": "1.0.0"
      },
      {
        "isLatest": true,
        "status": "active",
        "version": "1.1.0"
      }
    ]
  },
  "server": null,
  "strict": false,
  "version": "0.1.0",
  "warningCount": 1,
  "x402": null
}
```

A second live search:

```
python3 actions/mcp-registry-lint/mcp_registry_lint.py \
  --name 'ac.tandem/docs-mcp' \
  --no-units --json --timeout 30
```

Exit 0. One GET returned HTTP 200. Matched 3 rows: versions 0.3.0 and 0.3.1 had `isLatest` false, and version 0.3.2 had `isLatest` true. `errorCount` 0. `warningCount` 2. Both warnings are `stale_registry_duplicate`. `paid` false. `publishCalled` false. `httpMethod` on the only call was `GET`.

No live x402 URL was requested. The 402 `extensions.bazaar` cases ran against the local test server inside `tests/test_mcp_registry_lint.py`.

Contact: contact@neomorphic.io
