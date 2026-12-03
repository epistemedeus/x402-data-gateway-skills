#!/usr/bin/env python3
"""Unpaid live probe of the Move 37 #2 corpus.

Reads corpus/live-endpoints.json. Sends no payment signature and no
X-Pilot-QA header. Writes exact curl transcripts under transcripts/.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

ROOT = Path(__file__).resolve().parent
CORPUS = ROOT / "corpus" / "live-endpoints.json"
OUT = ROOT / "transcripts"
UA = "Move37-2-Research-Probe/1.0 (mailto:contact@neomorphic.io)"

# Execution routes: a POST body could be mistaken for a transfer. GET only.
GET_ONLY_PATHS = (
    "/api/send-native",
    "/api/send-token",
    "/shop/x402/buy",
)

MATERIAL_PREFIXES = (
    "missing-payment-required-header",
    "payment-required-undecodable",
    "payment-required-not-json",
    "payment-required-not-object",
    "payment-required-not-base64",
    "x402-version-not-2",
    "resource-missing",
    "resource-url-missing",
    "resource-url-mismatch",
    "accepts-missing",
    "accepts-empty",
    "accept-not-object",
    "accept-missing-",
    "accept-amount-not-atomic-string",
    "accept-max-timeout-not-number",
    "network-not-caip2",
    "exact-evm-eip3009-missing-name",
    "exact-evm-eip3009-missing-version",
    "header-body-conflict",
    "headers-exceed-16kib",
    "http-not-402",
    "initialize-http-",
    "initialize-unparsed",
    "initialize-jsonrpc-error",
    "initialize-missing-result",
    "initialize-missing-protocol-version",
    "tools-list-http-",
    "tools-list-unparsed",
    "tools-list-jsonrpc-error",
    "tools-list-missing-tools",
    "tool-missing-name",
    "tool-missing-input-schema",
    "tool-input-schema-not-object",
    "tool-input-schema-type-not-object",
    "tool-duplicate-name",
    "post-initialize-http-",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def protocol_hint(endpoint: dict) -> str:
    head = endpoint.get("body_head") or ""
    match = re.search(r'"protocolVersion"\s*:\s*"([^"]+)"', head)
    return match.group(1) if match else "2025-03-26"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def header_map(raw: str) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for line in raw.splitlines():
        if ":" not in line or line.startswith("HTTP/"):
            continue
        name, value = line.split(":", 1)
        found.setdefault(name.strip().lower(), []).append(value.strip())
    return found


def status_line(raw: str) -> str:
    for line in raw.splitlines():
        if line.startswith("HTTP/"):
            return line
    return ""


def status_code(raw: str) -> int | None:
    found: list[int] = []
    for line in raw.splitlines():
        if not line.startswith("HTTP/"):
            continue
        parts = line.split()
        if len(parts) >= 2 and parts[1].isdigit():
            found.append(int(parts[1]))
    return found[-1] if found else None


def curl(method: str, url: str, headers: list[tuple[str, str]], body: bytes | None, max_time: int) -> dict:
    header_lines = [f"{name}: {value}" for name, value in headers]
    header_lines.append("Connection: close")
    started = utc_now()
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="m37-") as tmp:
        header_path = Path(tmp) / "headers"
        body_path = Path(tmp) / "body"
        cmd = [
            "curl",
            "-sS",
            "--http1.1",
            "--globoff",
            "--path-as-is",
            "--max-redirs",
            "0",
            "--connect-timeout",
            "12",
            "--max-time",
            str(max_time),
            "-X",
            method,
            "-A",
            UA,
            "-D",
            str(header_path),
            "-o",
            str(body_path),
            "-w",
            "%{http_code} %{size_download}",
            "--trace-ascii",
            str(Path(tmp) / "trace"),
            "-H",
            "Connection: close",
        ]
        for name, value in headers:
            cmd.extend(["-H", f"{name}: {value}"])
        if body is not None:
            cmd.extend(["--data-binary", "@-"])
        cmd.append(url)
        proc = subprocess.run(cmd, input=body, capture_output=True, check=False)
        elapsed_ms = int((time.monotonic() - t0) * 1000)
        header_blob = header_path.read_bytes() if header_path.exists() else b""
        body_blob = body_path.read_bytes() if body_path.exists() else b""
        trace_path = Path(tmp) / "trace"
        trace_text = trace_path.read_text(encoding="utf-8", errors="replace") if trace_path.exists() else ""
    header_text = header_blob.decode("iso-8859-1", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
    return {
        "started_utc": started,
        "elapsed_ms": elapsed_ms,
        "curl_exit": proc.returncode,
        "stderr": proc.stderr.decode("utf-8", errors="replace")[:4000],
        "curl_writeout": proc.stdout.decode("utf-8", errors="replace").strip(),
        "header_text": header_text,
        "body": body_blob,
        "request_headers": header_lines,
        "method": method,
        "url": url,
        "request_body": body or b"",
        "trace": trace_text,
    }


def request_text(captured: dict) -> str:
    parts = urlsplit(captured["url"])
    target = parts.path or "/"
    if parts.query:
        target = f"{target}?{parts.query}"
    lines = [f"{captured['method']} {target} HTTP/1.1", f"Host: {parts.netloc}", f"User-Agent: {UA}"]
    lines.extend(captured["request_headers"])
    lines.append("")
    if captured["request_body"]:
        lines.append(captured["request_body"].decode("utf-8", errors="replace"))
    return "\n".join(lines)


def write_transcript(directory: Path, phase: str, captured: dict) -> dict:
    directory.mkdir(parents=True, exist_ok=True)
    body = captured["body"]
    digest = sha256(body)
    body_text = body.decode("utf-8", errors="replace")
    truncated = False
    shown = body_text
    if len(body) > 200_000:
        truncated = True
        shown = body_text[:100_000] + "\n\n__TRUNCATED_IN_TRANSCRIPT__\n\n" + body_text[-2000:]
    transcript = "\n".join(
        [
            "# move37-2 exact transcript",
            f"# started_utc: {captured['started_utc']}",
            f"# elapsed_ms: {captured['elapsed_ms']}",
            f"# curl_exit: {captured['curl_exit']}",
            f"# curl_writeout: {captured['curl_writeout']}",
            f"# url: {captured['url']}",
            f"# phase: {phase}",
            "# unpaid: yes",
            "# x_pilot_qa: absent",
            "# payment_signature: absent",
            "",
            "##### REQUEST",
            request_text(captured),
            "",
            "##### CURL_STDERR",
            captured["stderr"],
            "",
            "##### RESPONSE_HEADERS",
            captured["header_text"],
            "",
            "##### RESPONSE_BODY",
            shown,
            "",
            "##### BODY_SHA256",
            digest,
            "##### BODY_BYTES",
            str(len(body)),
            "##### BODY_TRUNCATED_IN_TRANSCRIPT",
            "yes" if truncated else "no",
            "",
        ]
    )
    (directory / f"{phase}.transcript.txt").write_text(transcript, encoding="utf-8")
    (directory / f"{phase}.headers.txt").write_text(captured["header_text"], encoding="utf-8")
    (directory / f"{phase}.body.bin").write_bytes(body)
    trace = captured.get("trace") or ""
    if len(trace) > 250_000:
        trace = trace[:200_000] + "\n__TRACE_TRUNCATED__\n" + trace[-20_000:]
    (directory / f"{phase}.trace.txt").write_text(trace, encoding="utf-8")
    meta = {
        "phase": phase,
        "url": captured["url"],
        "method": captured["method"],
        "started_utc": captured["started_utc"],
        "elapsed_ms": captured["elapsed_ms"],
        "curl_exit": captured["curl_exit"],
        "curl_writeout": captured["curl_writeout"],
        "stderr": captured["stderr"],
        "status_line": status_line(captured["header_text"]),
        "status": status_code(captured["header_text"]),
        "header_bytes": len(captured["header_text"].encode("utf-8")),
        "body_bytes": len(body),
        "body_sha256": digest,
        "content_type": (header_map(captured["header_text"]).get("content-type") or [""])[0],
    }
    (directory / f"{phase}.meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    return meta


def b64_json(value: str) -> tuple[dict | list | None, str]:
    compact = "".join(value.split())
    if compact.startswith("{") or compact.startswith("["):
        try:
            return json.loads(compact), "raw-json"
        except json.JSONDecodeError:
            return None, "raw-json-invalid"
    pad = "=" * ((4 - len(compact) % 4) % 4)
    try:
        raw = base64.b64decode(compact + pad, validate=True)
        return json.loads(raw.decode("utf-8")), "standard"
    except Exception:
        pass
    try:
        raw = base64.urlsafe_b64decode(compact + pad)
        return json.loads(raw.decode("utf-8")), "urlsafe"
    except Exception:
        return None, "undecodable"


def norm_url(url: str) -> str:
    parts = urlsplit(url.strip())
    path = parts.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, parts.query, ""))


def classify_payment_object(obj: dict, request_url: str, prefix: str = "") -> list[str]:
    codes: list[str] = []
    version = obj.get("x402Version")
    if version != 2:
        codes.append(f"{prefix}x402-version-not-2")
    resource = obj.get("resource")
    if not isinstance(resource, dict):
        codes.append(f"{prefix}resource-missing")
    else:
        resource_url = resource.get("url")
        if not isinstance(resource_url, str) or resource_url == "":
            codes.append(f"{prefix}resource-url-missing")
        elif norm_url(resource_url) != norm_url(request_url):
            codes.append(f"{prefix}resource-url-mismatch")
    accepts = obj.get("accepts")
    if not isinstance(accepts, list):
        codes.append(f"{prefix}accepts-missing")
        return codes
    if len(accepts) == 0:
        codes.append(f"{prefix}accepts-empty")
        return codes
    for index, accept in enumerate(accepts):
        tag = f"{prefix}accept-{index}-"
        if not isinstance(accept, dict):
            codes.append(f"{tag}not-object")
            continue
        for key, code in (
            ("scheme", "missing-scheme"),
            ("network", "missing-network"),
            ("amount", "missing-amount"),
            ("asset", "missing-asset"),
            ("payTo", "missing-payto"),
            ("maxTimeoutSeconds", "missing-max-timeout"),
        ):
            if key not in accept or accept[key] in ("", None):
                codes.append(f"{tag}{code}")
        amount = accept.get("amount")
        if "amount" in accept and amount not in ("", None):
            if not isinstance(amount, str) or not re.fullmatch(r"[0-9]+", amount):
                codes.append(f"{tag}amount-not-atomic-string")
        timeout = accept.get("maxTimeoutSeconds")
        if "maxTimeoutSeconds" in accept and timeout not in ("", None):
            if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
                codes.append(f"{tag}max-timeout-not-number")
        network = accept.get("network")
        if isinstance(network, str) and network != "" and ":" not in network:
            codes.append(f"{tag}network-not-caip2")
        scheme = accept.get("scheme")
        extra = accept.get("extra") if isinstance(accept.get("extra"), dict) else {}
        method = extra.get("assetTransferMethod")
        eip3009 = scheme == "exact" and isinstance(network, str) and network.startswith("eip155:") and method in (None, "eip3009")
        if eip3009:
            if "name" not in extra or extra.get("name") in ("", None):
                codes.append(f"{tag}exact-evm-eip3009-missing-name")
            if "version" not in extra or extra.get("version") in ("", None):
                codes.append(f"{tag}exact-evm-eip3009-missing-version")
    return codes


def payment_signature(obj: dict) -> dict:
    accepts = obj.get("accepts") if isinstance(obj.get("accepts"), list) else []
    slim = []
    for accept in accepts:
        if not isinstance(accept, dict):
            slim.append(None)
            continue
        extra = accept.get("extra") if isinstance(accept.get("extra"), dict) else {}
        slim.append(
            {
                "scheme": accept.get("scheme"),
                "network": accept.get("network"),
                "amount": accept.get("amount"),
                "asset": accept.get("asset"),
                "payTo": accept.get("payTo"),
                "maxTimeoutSeconds": accept.get("maxTimeoutSeconds"),
                "name": extra.get("name"),
                "version": extra.get("version"),
                "assetTransferMethod": extra.get("assetTransferMethod"),
            }
        )
    resource = obj.get("resource") if isinstance(obj.get("resource"), dict) else {}
    return {"x402Version": obj.get("x402Version"), "resource_url": resource.get("url"), "accepts": slim}


def classify_x402(captured: dict) -> dict:
    headers = header_map(captured["header_text"])
    code = status_code(captured["header_text"])
    findings: list[str] = []
    parsed = None
    encoding = None
    header_values = headers.get("payment-required", [])
    if captured["curl_exit"] != 0 and code is None:
        findings.append(f"transport-error-{captured['curl_exit']}")
    elif code != 402:
        findings.append(f"http-not-402-{code}")
    else:
        if not header_values:
            findings.append("missing-payment-required-header")
        else:
            parsed, encoding = b64_json(header_values[0])
            if encoding == "raw-json":
                findings.append("payment-required-not-base64")
            if parsed is None:
                findings.append("payment-required-undecodable")
            elif not isinstance(parsed, dict):
                findings.append("payment-required-not-object")
            else:
                findings.extend(classify_payment_object(parsed, captured["url"]))
        if len(captured["header_text"].encode("utf-8")) > 16384:
            findings.append("headers-exceed-16kib")
    body_obj = None
    body_conflict = []
    try:
        body_obj = json.loads(captured["body"].decode("utf-8"))
    except Exception:
        body_obj = None
    if isinstance(parsed, dict) and isinstance(body_obj, dict) and "accepts" in body_obj and "x402Version" in body_obj:
        if payment_signature(parsed) != payment_signature(body_obj):
            findings.append("header-body-conflict")
            body_conflict = [payment_signature(parsed), payment_signature(body_obj)]
    return {
        "status": code,
        "findings": findings,
        "encoding": encoding,
        "header_present": bool(header_values),
        "header_chars": len(header_values[0]) if header_values else 0,
        "payment": payment_signature(parsed) if isinstance(parsed, dict) else None,
        "body_payment": payment_signature(body_obj) if isinstance(body_obj, dict) and "accepts" in body_obj else None,
        "body_conflict": body_conflict,
        "expose_headers": headers.get("access-control-expose-headers", []),
        "allow_origin": headers.get("access-control-allow-origin", []),
        "www_authenticate": headers.get("www-authenticate", []),
    }


def parse_mcp_payload(header_text: str, body: bytes) -> tuple[dict | None, str]:
    ctype = (header_map(header_text).get("content-type") or [""])[0].lower()
    text = body.decode("utf-8", errors="replace")
    sse = "text/event-stream" in ctype or text.lstrip().startswith("event:") or text.lstrip().startswith("data:")
    if sse:
        data_lines: list[str] = []
        saw = False
        for line in text.splitlines():
            if line.startswith("data:"):
                saw = True
                data_lines.append(line[5:].lstrip())
            elif saw and line.strip() == "":
                break
        raw = "\n".join(data_lines).strip()
        try:
            parsed = json.loads(raw)
            return (parsed if isinstance(parsed, dict) else None), "sse"
        except Exception:
            return None, "sse-unparsed"
    try:
        parsed = json.loads(text)
        return (parsed if isinstance(parsed, dict) else None), "json"
    except Exception:
        return None, "unparsed"


def classify_initialize(captured: dict) -> dict:
    code = status_code(captured["header_text"])
    payload, shape = parse_mcp_payload(captured["header_text"], captured["body"])
    findings: list[str] = []
    if captured["curl_exit"] != 0 and code is None:
        findings.append(f"transport-error-{captured['curl_exit']}")
    elif code != 200:
        findings.append(f"initialize-http-{code}")
    if code == 200 and payload is None:
        findings.append("initialize-unparsed")
    error = payload.get("error") if isinstance(payload, dict) else None
    result = payload.get("result") if isinstance(payload, dict) else None
    if isinstance(error, dict):
        findings.append("initialize-jsonrpc-error")
    if code == 200 and payload is not None and not isinstance(result, dict):
        findings.append("initialize-missing-result")
    protocol = result.get("protocolVersion") if isinstance(result, dict) else None
    if code == 200 and isinstance(result, dict) and not isinstance(protocol, str):
        findings.append("initialize-missing-protocol-version")
    session = (header_map(captured["header_text"]).get("mcp-session-id") or [None])[0]
    message = error.get("message") if isinstance(error, dict) else ""
    return {
        "status": code,
        "shape": shape,
        "findings": findings,
        "protocol": protocol,
        "session": session,
        "error_message": message if isinstance(message, str) else "",
        "jsonrpc": payload.get("jsonrpc") if isinstance(payload, dict) else None,
    }


def classify_tools(captured: dict) -> dict:
    code = status_code(captured["header_text"])
    payload, shape = parse_mcp_payload(captured["header_text"], captured["body"])
    findings: list[str] = []
    names: list[str] = []
    if captured["curl_exit"] != 0 and code is None:
        findings.append(f"transport-error-{captured['curl_exit']}")
    elif code != 200:
        findings.append(f"tools-list-http-{code}")
    if payload is None and code == 200:
        findings.append("tools-list-unparsed")
    error = payload.get("error") if isinstance(payload, dict) else None
    if isinstance(error, dict):
        findings.append("tools-list-jsonrpc-error")
    result = payload.get("result") if isinstance(payload, dict) else None
    tools = result.get("tools") if isinstance(result, dict) else None
    if code == 200 and isinstance(result, dict) and not isinstance(tools, list):
        findings.append("tools-list-missing-tools")
    if isinstance(tools, list):
        seen: set[str] = set()
        for tool in tools:
            if not isinstance(tool, dict):
                findings.append("tool-not-object")
                continue
            name = tool.get("name")
            if not isinstance(name, str) or name == "":
                findings.append("tool-missing-name")
            else:
                if name in seen:
                    findings.append(f"tool-duplicate-name-{name}")
                seen.add(name)
                names.append(name)
            schema = tool.get("inputSchema")
            if schema is None:
                findings.append(f"tool-missing-input-schema-{name}")
            elif not isinstance(schema, dict):
                findings.append(f"tool-input-schema-not-object-{name}")
            elif schema.get("type") != "object":
                findings.append(f"tool-input-schema-type-not-object-{name}")
    message = error.get("message") if isinstance(error, dict) else ""
    return {
        "status": code,
        "shape": shape,
        "findings": findings,
        "tool_count": len(names),
        "tool_names": names[:80],
        "error_message": message if isinstance(message, str) else "",
        "jsonrpc": payload.get("jsonrpc") if isinstance(payload, dict) else None,
    }


def mcp_headers(protocol: str, session: str | None) -> list[tuple[str, str]]:
    headers = [
        ("Content-Type", "application/json"),
        ("Accept", "application/json, text/event-stream"),
        ("MCP-Protocol-Version", protocol),
    ]
    if session:
        headers.append(("Mcp-Session-Id", session))
    return headers


def mcp_sequence(url: str, protocol: str, directory: Path) -> dict:
    init_body = json.dumps(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": protocol,
                "capabilities": {},
                "clientInfo": {"name": "move37-2-research-probe", "version": "1.0.0"},
            },
        },
        separators=(",", ":"),
    ).encode()
    init = curl("POST", url, mcp_headers(protocol, None), init_body, 18)
    init_meta = write_transcript(directory, "initialize", init)
    init_class = classify_initialize(init)
    used_protocol = protocol
    if init_class["findings"] == ["initialize-jsonrpc-error"] and "protocol" in init_class["error_message"].lower():
        retry_protocol = "2025-06-18" if protocol != "2025-06-18" else "2025-03-26"
        retry_body = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": retry_protocol,
                    "capabilities": {},
                    "clientInfo": {"name": "move37-2-research-probe", "version": "1.0.0"},
                },
            },
            separators=(",", ":"),
        ).encode()
        retried = curl("POST", url, mcp_headers(retry_protocol, None), retry_body, 18)
        write_transcript(directory, "initialize-retry", retried)
        retry_class = classify_initialize(retried)
        if "initialize-jsonrpc-error" not in retry_class["findings"] and "initialize-missing-result" not in retry_class["findings"]:
            init = retried
            init_class = retry_class
            init_meta = write_transcript(directory, "initialize", retried)
            used_protocol = retry_protocol
            init_class["retried_protocol"] = retry_protocol
        else:
            init_class["retry_findings"] = retry_class["findings"]
    negotiated = init_class.get("protocol") or used_protocol
    session = init_class.get("session")
    note_body = json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}, separators=(",", ":")).encode()
    note = curl("POST", url, mcp_headers(negotiated, session), note_body, 12)
    note_meta = write_transcript(directory, "notifications-initialized", note)
    list_body = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}}, separators=(",", ":")).encode()
    listed = curl("POST", url, mcp_headers(negotiated, session), list_body, 18)
    list_meta = write_transcript(directory, "tools-list", listed)
    list_class = classify_tools(listed)
    findings = list(init_class["findings"])
    # A held-open SSE stream times out after the message arrived. That is not a tool failure
    # when the body parsed and the HTTP status is 200.
    if any(item.startswith("transport-error") for item in list_class["findings"]) and list_class["status"] == 200:
        list_class["findings"] = [item for item in list_class["findings"] if not item.startswith("transport-error")]
        list_class["stream_held_open"] = True
    findings.extend(list_class["findings"])
    return {
        "initialize": {**init_meta, **{k: v for k, v in init_class.items() if k != "findings"}, "findings": init_class["findings"]},
        "notifications_initialized_status": status_code(note["header_text"]),
        "notifications_meta": note_meta,
        "tools_list": {**list_meta, **{k: v for k, v in list_class.items() if k != "findings"}, "findings": list_class["findings"]},
        "findings": findings,
    }


def x402_sequence(url: str, directory: Path, allow_post: bool) -> dict:
    headers = [("Accept", "application/json")]
    primary = curl("GET", url, headers, None, 20)
    primary_meta = write_transcript(directory, "get", primary)
    primary_class = classify_x402(primary)
    post = None
    material = [item for item in primary_class["findings"] if not item.startswith("transport-error")]
    if material and allow_post and not any(item.startswith("transport-error") for item in primary_class["findings"]):
        posted = curl(
            "POST",
            url,
            [("Accept", "application/json"), ("Content-Type", "application/json")],
            b"{}",
            20,
        )
        post_meta = write_transcript(directory, "post-empty", posted)
        post_class = classify_x402(posted)
        post = {"meta": post_meta, **post_class}
    findings = list(primary_class["findings"])
    if post is not None:
        # A bad GET plus a payable POST is a method mismatch, not an unpayable route.
        post_material = [item for item in post["findings"] if item != "http-not-402-200"]
        if post_material == [] or post_material == ["http-not-402-200"]:
            findings = ["get-challenge-defective-post-payable" if findings else "post-payable"]
            findings.append("get-codes:" + ",".join(primary_class["findings"]))
        else:
            findings.append("post-also-defective")
            findings.extend(f"post-{item}" for item in post["findings"])
    return {"get": {**primary_meta, **primary_class}, "post": post, "findings": findings}


def material_findings(codes: list[str]) -> list[str]:
    skipped = ("transport-error", "get-codes:", "probe-exception")
    return [code for code in codes if not code.startswith(skipped)]


def probe_one(endpoint: dict, attempt: str) -> dict:
    n = endpoint["n"]
    url = endpoint["url"]
    kind = endpoint["kind"]
    directory = OUT / f"n{n:02d}" / attempt
    record = {
        "n": n,
        "url": url,
        "kind": kind,
        "name": endpoint.get("name"),
        "attempt": attempt,
        "started_utc": utc_now(),
    }
    try:
        if kind == "mcp":
            record.update(mcp_sequence(url, protocol_hint(endpoint), directory))
        elif kind == "x402":
            path = urlsplit(url).path
            allow_post = not any(piece in path for piece in GET_ONLY_PATHS)
            record.update(x402_sequence(url, directory, allow_post))
        else:
            record["findings"] = ["unknown-kind"]
    except Exception as exc:  # probe must record the failure, not invent a result
        record["findings"] = [f"probe-exception-{type(exc).__name__}"]
        record["exception"] = str(exc)[:500]
    record["finished_utc"] = utc_now()
    record["material"] = material_findings(record.get("findings") or [])
    (directory / "summary.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"n{n:02d} {attempt} {kind} status_findings={record.get('material') or record.get('findings')}", flush=True)
    return record


def main() -> int:
    endpoints = json.loads(CORPUS.read_text(encoding="utf-8"))["endpoints"]
    if len(sys.argv) >= 3 and sys.argv[1] == "--only":
        chosen = {int(item) for item in sys.argv[2].split(",")}
        endpoints = [item for item in endpoints if item["n"] in chosen]
    OUT.mkdir(parents=True, exist_ok=True)
    first: dict[int, dict] = {}
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(probe_one, endpoint, "pass1") for endpoint in endpoints]
        for future in as_completed(futures):
            result = future.result()
            first[result["n"]] = result
    needs_confirm = []
    for endpoint in endpoints:
        result = first[endpoint["n"]]
        if result.get("material") or any(str(item).startswith("transport-error") for item in result.get("findings") or []):
            needs_confirm.append(endpoint)
    second: dict[int, dict] = {}
    if needs_confirm:
        time.sleep(1)
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(probe_one, endpoint, "pass2") for endpoint in needs_confirm]
            for future in as_completed(futures):
                result = future.result()
                second[result["n"]] = result
    rows = []
    for endpoint in endpoints:
        n = endpoint["n"]
        row = {"pass1": first[n]}
        if n in second:
            row["pass2"] = second[n]
            row["refetch_match"] = first[n].get("material") == second[n].get("material") and bool(first[n].get("material"))
        else:
            row["refetch_match"] = False
        rows.append(row)
    report = {"probed_at_utc": utc_now(), "endpoints": rows}
    (ROOT / "probe-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    matched = sum(1 for row in rows if row["refetch_match"])
    print(f"done endpoints={len(rows)} confirmed_material={matched}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
