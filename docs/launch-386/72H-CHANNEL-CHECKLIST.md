# 72 hour channel checklist

Contact: contact@neomorphic.io

posted=false

external_posts=0

show_hn_posted=false

x_thread_posted=false

devto_posted=false

communities_posted=false

This checklist posts nothing. Research method: x-twitter-agentic-research v1.6. Figures and clocks are in [the state note](STATE-OF-AGENT-PROTOCOLS-386.md). The unposted drafts are in [the Show HN and X file](SHOW-HN-AND-X-LAUNCH-386.md). The 20 cards are in [TOP-20-HANDBACK-CARDS.md](../../experiments/fix-your-score-v1/TOP-20-HANDBACK-CARDS.md).

`live_production` is the public lab and House API. On the 2026-12-03T09:54Z read they serve 254-target EXP-013. `file_on_main` is the 386-target v4 file at `f111f68dd3c5658488242e9ef5b433e8c58e25fd`. A post that merges those two numbers is wrong even if both numbers are real.

Probes that send `X-Pilot-QA: 1` stay in the record. Do not describe them as outside agent traffic. Do not describe them as outside customer revenue. Do not subtract `qaExcludedCount` from either.

## Hour 0

- [ ] Read the state note and keep `live_production` in one paragraph and `file_on_main` in another.
- [ ] Confirm this file still says posted=false, show_hn_posted=false, x_thread_posted=false, devto_posted=false, and communities_posted=false.
- [ ] Run the two checks in the command block below. The live check expects 254. The file check expects 386. Do not swap them.
- [ ] Do not submit the Show HN draft.
- [ ] Do not post the X thread.
- [ ] Do not publish a Dev.to article.
- [ ] Do not post a community note, and do not add a competitor link to one.
- [ ] Do not send a DM. Do not open a GitHub issue from this package. Do not create the three mirror repositories. Do not tag v0.1.0.

## Hour 24

- [ ] Optional: one unpaid GET of a host badge from the handback file. Record the HTTP status in a private note. Do not paste it into a public reply.
- [ ] Leave every posted flag false.
- [ ] Do not answer another person's thread with the Show HN body.

## Hour 48

- [ ] If `conformance-index/index-2026-12-03-v4.json` on disk is unchanged, do not regenerate the cards.
- [ ] If that file changed, run `python3 experiments/fix-your-score-v1/generate_fix_cards.py` and `python3 experiments/fix-your-score-v1/test_fix_your_score.py`. Still do not post the cards.
- [ ] Compare card 1 with the committed handback. A new rank is a file change, not a live lab change.

## Hour 72

- [ ] Re-run the two checks below.
- [ ] If the live API is still 254 and the v4 file is still 386, any human post must say both, in separate sentences.
- [ ] This package does not flip posted=false. A later commit may do that only after a person reads both checks.
- [ ] Remediation contact stays contact@neomorphic.io.

## Checks a person can run

The shell block is a procedure. Opening this file does not run it.

```bash
set -euo pipefail
UA="Pilot-LaunchDocs/1.0 (contact@neomorphic.io)"

curl -fsS -A "$UA" -H "X-Pilot-QA: 1" \
  "https://api.neomorphic.io/api/lab/v1/conformance-index" \
  | python3 -c 'import json,sys; d=json.load(sys.stdin); n=d["totals"]["measured"]; e=len(d["entries"]); assert n==254 and e==254 and d["artifact"]=="2026-12-03-v3", (n, e, d.get("artifact")); print("live api", n, d["artifact"])'

python3 -c 'import json; d=json.load(open("conformance-index/index-2026-12-03-v4.json")); assert d["counts"]["targets"]==386; x=d["counts"]["by_protocol"]["x402"]; assert x["fail_percent"]==82.0; print("file", d["counts"]["targets"], "x402 fail pct", x["fail_percent"])'
```

The host badge pattern, with `HOST` set to a hostname from a handback card, is `https://api.neomorphic.io/api/lab/v1/conformance-index/badge.svg?host=HOST`. The generic badge `badge.svg?target=HOST&status=pass` paints the query. It is not the index verdict.

Contact: contact@neomorphic.io
