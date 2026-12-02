# Wave 7 verification

Recorded 2026-12-02 on the Cursor VM. Every URL below was fetched by the command in the same section. `paid` is false on every report. No request used `tools/call`. No payment header was sent.

## Unit tests

Python, from the repository root:

```
python3 -m unittest tests.test_mcp_wire_check tests.test_a2a_card_lint
```

Result:

```
Ran 19 tests in the final run
OK
```

The 19 tests are 13 in `tests/test_mcp_wire_check.py` and 6 in `tests/test_a2a_card_lint.py`. Failures: 0. Errors: 0.

Node, same checkout:

```
node --test tests/*.test.mjs
```

Result:

```
# tests 184
# pass 176
# fail 0
# skipped 8
```

The 8 skips are pre-existing optional tests. They require `EIN_LEAN_ROOT`, `HERMES_BIN`, `SAMEDAYDESK_CURRENT_MERCHANT`, or a pinned merchant checkout that is not on this VM. They are not failures of these checkers.

## Live smoke

Each command printed JSON on stdout and wrote nothing to stderr. Exit code follows the command.

### https://mcp.deepwiki.com/mcp

```
python3 actions/mcp-wire-check/mcp_wire_check.py --url https://mcp.deepwiki.com/mcp --no-units --timeout 40 --max-pages 4 --json
```

Exit 0. Stdout:

```json
{
  "calls": [
    {
      "contentType": "text/event-stream",
      "httpStatus": 200,
      "rpcMethod": "initialize"
    },
    {
      "contentType": "application/json",
      "httpStatus": 202,
      "rpcMethod": "notifications/initialized"
    },
    {
      "contentType": "text/event-stream",
      "httpStatus": 200,
      "rpcMethod": "tools/list"
    }
  ],
  "checker": "mcp-wire-check",
  "contact": "contact@neomorphic.io",
  "era": "legacy",
  "errorCount": 0,
  "findings": [
    {
      "code": "boolean_schema",
      "message": "Tool ask_wiki_question contains boolean JSON Schema values at inputSchema.additionalProperties.",
      "remediation": "Remediation: compare this finding with https://neomorphic.io/commons/units.json. Diagnostic walkthrough: https://neomorphic.io/lab/doctor/. Optional escalation: https://samedaydesk.com/start.md. Expected commons unit ku_66fef3232ff2023bba503699407767c4 was not in the loaded catalog. No fix text was invented.",
      "severity": "warning",
      "spec": [
        "https://modelcontextprotocol.io/specification/2025-06-18/server/tools"
      ],
      "unit": {
        "action": "",
        "catalogMatch": false,
        "id": "ku_66fef3232ff2023bba503699407767c4",
        "summary": ""
      }
    },
    {
      "code": "boolean_schema",
      "message": "Tool read_wiki_contents contains boolean JSON Schema values at inputSchema.additionalProperties.",
      "remediation": "Remediation: compare this finding with https://neomorphic.io/commons/units.json. Diagnostic walkthrough: https://neomorphic.io/lab/doctor/. Optional escalation: https://samedaydesk.com/start.md. Expected commons unit ku_66fef3232ff2023bba503699407767c4 was not in the loaded catalog. No fix text was invented.",
      "severity": "warning",
      "spec": [
        "https://modelcontextprotocol.io/specification/2025-06-18/server/tools"
      ],
      "unit": {
        "action": "",
        "catalogMatch": false,
        "id": "ku_66fef3232ff2023bba503699407767c4",
        "summary": ""
      }
    },
    {
      "code": "boolean_schema",
      "message": "Tool read_wiki_structure contains boolean JSON Schema values at inputSchema.additionalProperties.",
      "remediation": "Remediation: compare this finding with https://neomorphic.io/commons/units.json. Diagnostic walkthrough: https://neomorphic.io/lab/doctor/. Optional escalation: https://samedaydesk.com/start.md. Expected commons unit ku_66fef3232ff2023bba503699407767c4 was not in the loaded catalog. No fix text was invented.",
      "severity": "warning",
      "spec": [
        "https://modelcontextprotocol.io/specification/2025-06-18/server/tools"
      ],
      "unit": {
        "action": "",
        "catalogMatch": false,
        "id": "ku_66fef3232ff2023bba503699407767c4",
        "summary": ""
      }
    }
  ],
  "negotiatedVersion": "2025-06-18",
  "offeredVersion": "2025-06-18",
  "ok": true,
  "pages": 1,
  "paid": false,
  "recoveries": [],
  "serverInfo": {
    "name": "DeepWiki",
    "version": "4.0.2"
  },
  "session": {
    "length": 0,
    "present": false,
    "valid": false
  },
  "strict": false,
  "toolCount": 3,
  "tools": [
    {
      "hasInputSchema": true,
      "name": "ask_wiki_question"
    },
    {
      "hasInputSchema": true,
      "name": "read_wiki_contents"
    },
    {
      "hasInputSchema": true,
      "name": "read_wiki_structure"
    }
  ],
  "toolsCallSent": false,
  "url": "https://mcp.deepwiki.com/mcp",
  "version": "0.1.0",
  "warningCount": 3
}
```

### https://mcp.context7.com/mcp

```
python3 actions/mcp-wire-check/mcp_wire_check.py --url https://mcp.context7.com/mcp --no-units --timeout 40 --max-pages 4 --json
```

Exit 0. Stdout:

```json
{
  "calls": [
    {
      "contentType": "text/event-stream",
      "httpStatus": 200,
      "rpcMethod": "initialize"
    },
    {
      "contentType": "",
      "httpStatus": 202,
      "rpcMethod": "notifications/initialized"
    },
    {
      "contentType": "text/event-stream",
      "httpStatus": 200,
      "rpcMethod": "tools/list"
    }
  ],
  "checker": "mcp-wire-check",
  "contact": "contact@neomorphic.io",
  "era": "legacy",
  "errorCount": 0,
  "findings": [],
  "negotiatedVersion": "2025-06-18",
  "offeredVersion": "2025-06-18",
  "ok": true,
  "pages": 1,
  "paid": false,
  "recoveries": [],
  "serverInfo": {
    "name": "Context7",
    "version": "4.9.2"
  },
  "session": {
    "length": 0,
    "present": false,
    "valid": false
  },
  "strict": false,
  "toolCount": 2,
  "tools": [
    {
      "hasInputSchema": true,
      "name": "resolve-library-id"
    },
    {
      "hasInputSchema": true,
      "name": "query-docs"
    }
  ],
  "toolsCallSent": false,
  "url": "https://mcp.context7.com/mcp",
  "version": "0.1.0",
  "warningCount": 0
}
```

### https://gitmcp.io/docs

```
python3 actions/mcp-wire-check/mcp_wire_check.py --url https://gitmcp.io/docs --no-units --timeout 40 --max-pages 4 --json
```

Exit 0. Stdout:

```json
{
  "calls": [
    {
      "contentType": "text/event-stream",
      "httpStatus": 200,
      "rpcMethod": "initialize"
    },
    {
      "contentType": "",
      "httpStatus": 202,
      "rpcMethod": "notifications/initialized"
    },
    {
      "contentType": "text/event-stream",
      "httpStatus": 200,
      "rpcMethod": "tools/list"
    }
  ],
  "checker": "mcp-wire-check",
  "contact": "contact@neomorphic.io",
  "era": "legacy",
  "errorCount": 0,
  "findings": [
    {
      "code": "boolean_schema",
      "message": "Tool match_common_libs_owner_repo_mapping contains boolean JSON Schema values at inputSchema.additionalProperties.",
      "remediation": "Remediation: compare this finding with https://neomorphic.io/commons/units.json. Diagnostic walkthrough: https://neomorphic.io/lab/doctor/. Optional escalation: https://samedaydesk.com/start.md. Expected commons unit ku_66fef3232ff2023bba503699407767c4 was not in the loaded catalog. No fix text was invented.",
      "severity": "warning",
      "spec": [
        "https://modelcontextprotocol.io/specification/2025-06-18/server/tools"
      ],
      "unit": {
        "action": "",
        "catalogMatch": false,
        "id": "ku_66fef3232ff2023bba503699407767c4",
        "summary": ""
      }
    },
    {
      "code": "boolean_schema",
      "message": "Tool fetch_generic_documentation contains boolean JSON Schema values at inputSchema.additionalProperties.",
      "remediation": "Remediation: compare this finding with https://neomorphic.io/commons/units.json. Diagnostic walkthrough: https://neomorphic.io/lab/doctor/. Optional escalation: https://samedaydesk.com/start.md. Expected commons unit ku_66fef3232ff2023bba503699407767c4 was not in the loaded catalog. No fix text was invented.",
      "severity": "warning",
      "spec": [
        "https://modelcontextprotocol.io/specification/2025-06-18/server/tools"
      ],
      "unit": {
        "action": "",
        "catalogMatch": false,
        "id": "ku_66fef3232ff2023bba503699407767c4",
        "summary": ""
      }
    },
    {
      "code": "boolean_schema",
      "message": "Tool search_generic_documentation contains boolean JSON Schema values at inputSchema.additionalProperties.",
      "remediation": "Remediation: compare this finding with https://neomorphic.io/commons/units.json. Diagnostic walkthrough: https://neomorphic.io/lab/doctor/. Optional escalation: https://samedaydesk.com/start.md. Expected commons unit ku_66fef3232ff2023bba503699407767c4 was not in the loaded catalog. No fix text was invented.",
      "severity": "warning",
      "spec": [
        "https://modelcontextprotocol.io/specification/2025-06-18/server/tools"
      ],
      "unit": {
        "action": "",
        "catalogMatch": false,
        "id": "ku_66fef3232ff2023bba503699407767c4",
        "summary": ""
      }
    },
    {
      "code": "boolean_schema",
      "message": "Tool search_generic_code contains boolean JSON Schema values at inputSchema.additionalProperties.",
      "remediation": "Remediation: compare this finding with https://neomorphic.io/commons/units.json. Diagnostic walkthrough: https://neomorphic.io/lab/doctor/. Optional escalation: https://samedaydesk.com/start.md. Expected commons unit ku_66fef3232ff2023bba503699407767c4 was not in the loaded catalog. No fix text was invented.",
      "severity": "warning",
      "spec": [
        "https://modelcontextprotocol.io/specification/2025-06-18/server/tools"
      ],
      "unit": {
        "action": "",
        "catalogMatch": false,
        "id": "ku_66fef3232ff2023bba503699407767c4",
        "summary": ""
      }
    },
    {
      "code": "boolean_schema",
      "message": "Tool fetch_generic_url_content contains boolean JSON Schema values at inputSchema.additionalProperties.",
      "remediation": "Remediation: compare this finding with https://neomorphic.io/commons/units.json. Diagnostic walkthrough: https://neomorphic.io/lab/doctor/. Optional escalation: https://samedaydesk.com/start.md. Expected commons unit ku_66fef3232ff2023bba503699407767c4 was not in the loaded catalog. No fix text was invented.",
      "severity": "warning",
      "spec": [
        "https://modelcontextprotocol.io/specification/2025-06-18/server/tools"
      ],
      "unit": {
        "action": "",
        "catalogMatch": false,
        "id": "ku_66fef3232ff2023bba503699407767c4",
        "summary": ""
      }
    }
  ],
  "negotiatedVersion": "2025-03-26",
  "offeredVersion": "2025-06-18",
  "ok": true,
  "pages": 1,
  "paid": false,
  "recoveries": [],
  "serverInfo": {
    "name": "GitMCP",
    "version": "1.1.0"
  },
  "session": {
    "length": 64,
    "present": true,
    "valid": true
  },
  "strict": false,
  "toolCount": 5,
  "tools": [
    {
      "hasInputSchema": true,
      "name": "match_common_libs_owner_repo_mapping"
    },
    {
      "hasInputSchema": true,
      "name": "fetch_generic_documentation"
    },
    {
      "hasInputSchema": true,
      "name": "search_generic_documentation"
    },
    {
      "hasInputSchema": true,
      "name": "search_generic_code"
    },
    {
      "hasInputSchema": true,
      "name": "fetch_generic_url_content"
    }
  ],
  "toolsCallSent": false,
  "url": "https://gitmcp.io/docs",
  "version": "0.1.0",
  "warningCount": 5
}
```

### https://weverlabs.com

```
python3 actions/a2a-card-lint/a2a_card_lint.py --url https://weverlabs.com --no-units --timeout 25 --json
```

Exit 0. The checker requested `https://weverlabs.com/.well-known/agent-card.json` with GET. Stdout:

```json
{
  "calls": [
    {
      "httpMethod": "GET",
      "httpStatus": 200,
      "url": "https://weverlabs.com/.well-known/agent-card.json"
    }
  ],
  "checker": "a2a-card-lint",
  "contact": "contact@neomorphic.io",
  "endpointUrls": [
    "https://weverlabs.com/a2a/"
  ],
  "errorCount": 0,
  "findings": [],
  "generation": "0.3",
  "headerSizes": [
    {
      "block": 1073,
      "label": "https://weverlabs.com/.well-known/agent-card.json",
      "lines": 19,
      "maxLine": 375,
      "url": "https://weverlabs.com/.well-known/agent-card.json"
    }
  ],
  "legacyUrl": "https://weverlabs.com/.well-known/agent.json",
  "method": "GET",
  "name": "Wever Labs",
  "ok": true,
  "paid": false,
  "primaryUrl": "https://weverlabs.com/.well-known/agent-card.json",
  "recoveries": [],
  "signatureVerification": "not-present",
  "signaturesChecked": 0,
  "source": "https://weverlabs.com/.well-known/agent-card.json",
  "strict": false,
  "url": "https://weverlabs.com",
  "version": "0.1.0",
  "warningCount": 0
}
```

## Catalog attachment

The four reports above used `--no-units`, so a missing catalog is stated in those findings and no unit summary was invented.

A second unpaid run of the same DeepWiki URL loaded the default catalog `https://neomorphic.io/commons/units.json`:

```
python3 actions/mcp-wire-check/mcp_wire_check.py --url https://mcp.deepwiki.com/mcp --timeout 40 --max-pages 2 --json
```

Exit 0. `ok` true, `errorCount` 0, `warningCount` 3, `paid` false, `toolsCallSent` false. The first finding is `boolean_schema` with `catalogMatch` true for `ku_66fef3232ff2023bba503699407767c4`. The loaded summary was: "A server lists tools fine in other clients, but the Python client shows none of them, with a pydantic dict_type error." The loaded action was: "Clients: upgrade mcp to 2.1.0 or later. Servers: write {} instead of true for an unconstrained property, so older clients keep working."

## What the checks did not do

No `tools/call`. No wallet. No payment. No POST except JSON-RPC `initialize`, `notifications/initialized`, and `tools/list` on the MCP URLs. The A2A check used GET only.
