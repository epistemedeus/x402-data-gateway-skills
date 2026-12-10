#!/usr/bin/env python3
"""Fetch public URLs and record status, final URL, byte length, and SHA-256.

The hash is of the decoded response body written by curl --compressed.
No secrets are read or sent. Contact in the User-Agent is contact@neomorphic.io.
"""

import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URLS = ROOT / "fetch-urls.json"
RAW = ROOT / "raw"
MANIFEST = ROOT / "fetch-manifest.jsonl"
UA = (
    "EIN-5472-GEO-Auditor/1.0 "
    "(+https://github.com/epistemedeus/x402-data-gateway-skills; "
    "contact@neomorphic.io)"
)


def fetch_one(item):
    url = item["url"]
    started = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    RAW.mkdir(parents=True, exist_ok=True)
    # Temporary names; renamed to the body hash after success or failure.
    token = hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]
    body_path = RAW / ("%s.body" % token)
    hdr_path = RAW / ("%s.headers" % token)
    cmd = [
        "curl",
        "-sS",
        "-L",
        "--compressed",
        "--max-redirs",
        "5",
        "--max-time",
        "50",
        "--retry",
        "1",
        "--retry-delay",
        "2",
        "-A",
        UA,
        "-H",
        "Accept: text/html,application/pdf,application/xhtml+xml,application/xml,text/plain,*/*;q=0.8",
        "-D",
        str(hdr_path),
        "-o",
        str(body_path),
        "-w",
        "%{http_code}\t%{url_effective}\t%{size_download}\t%{content_type}\t%{num_redirects}\t%{time_total}",
        url,
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=70)
        write_err = ""
        exit_code = proc.returncode
        stderr = (proc.stderr or "").strip()
        parts = (proc.stdout or "").rstrip("\n").split("\t")
    except subprocess.TimeoutExpired as exc:
        exit_code = 124
        stderr = "curl timeout"
        parts = []
        write_err = str(exc)
    status = parts[0] if len(parts) > 0 else ""
    final_url = parts[1] if len(parts) > 1 else ""
    size_download = parts[2] if len(parts) > 2 else ""
    content_type = parts[3] if len(parts) > 3 else ""
    num_redirects = parts[4] if len(parts) > 4 else ""
    time_total = parts[5] if len(parts) > 5 else ""
    body = b""
    if body_path.exists():
        body = body_path.read_bytes()
    digest = hashlib.sha256(body).hexdigest() if body else ""
    stored = ""
    if body:
        stored_path = RAW / (digest + ".body")
        if not stored_path.exists():
            stored_path.write_bytes(body)
        if body_path.resolve() != stored_path.resolve() and body_path.exists():
            body_path.unlink()
        stored = stored_path.name
    elif body_path.exists():
        body_path.unlink()
    header_text = ""
    if hdr_path.exists():
        header_text = hdr_path.read_text(errors="replace")
        # Drop Set-Cookie so a session cookie is not committed.
        kept = []
        for line in header_text.splitlines():
            if line.lower().startswith("set-cookie:"):
                kept.append("set-cookie: [redacted]")
            else:
                kept.append(line)
        header_text = "\n".join(kept) + "\n"
        hdr_stored = RAW / ((digest or token) + ".headers")
        # Headers can differ for identical bodies. Keep per URL token.
        hdr_stored = RAW / (token + ".headers")
        hdr_stored.write_text(header_text)
        if hdr_path.resolve() != hdr_stored.resolve():
            hdr_path.unlink(missing_ok=True)
        header_name = hdr_stored.name
    else:
        header_name = ""
    record = {
        "url": url,
        "role": item.get("role"),
        "note": item.get("note"),
        "state": item.get("state"),
        "fetched_at": started,
        "curl_exit": exit_code,
        "http_status": status,
        "final_url": final_url,
        "content_type": content_type,
        "curl_size_download": size_download,
        "body_bytes": len(body),
        "sha256": digest,
        "num_redirects": num_redirects,
        "time_total": time_total,
        "body_file": stored,
        "header_file": header_name,
        "curl_stderr": stderr[:500],
        "error": write_err[:500],
    }
    return record


def main():
    payload = json.loads(URLS.read_text())
    items = payload["items"]
    if "--limit" in sys.argv:
        n = int(sys.argv[sys.argv.index("--limit") + 1])
        items = items[:n]
    records = []
    with ThreadPoolExecutor(max_workers=5) as pool:
        futs = [pool.submit(fetch_one, item) for item in items]
        done = 0
        for fut in as_completed(futs):
            rec = fut.result()
            records.append(rec)
            done += 1
            print(
                "%s %s %s %s" % (done, rec["http_status"], rec["body_bytes"], rec["url"]),
                flush=True,
            )
    # Stable order follows the input list.
    order = {item["url"]: i for i, item in enumerate(items)}
    records.sort(key=lambda r: order.get(r["url"], 10**9))
    with MANIFEST.open("w") as fh:
        for rec in records:
            fh.write(json.dumps(rec, sort_keys=True) + "\n")
    summary = {
        "fetched_at_last": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "count": len(records),
        "http_200": sum(1 for r in records if r["http_status"] == "200"),
        "other": sum(1 for r in records if r["http_status"] != "200"),
    }
    (ROOT / "fetch-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
