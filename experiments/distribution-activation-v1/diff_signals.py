#!/usr/bin/env python3
"""Diff two external signal snapshots and/or two cold-agent funnel baselines.

Stdlib only. No install. No network. Contact: contact@neomorphic.io

QA seed is 1. A skills.sh installs value of 1 is that seed and is excluded
from demand. Organic installs for a skill are max(installs - 1, 0). The
scorecard lists a skill only when its installs count is greater than 1.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

CONTACT = "contact@neomorphic.io"
QA_SEED = 1
PERSONAS = (
    ("p1", "seller"),
    ("p2", "mcp"),
    ("p3", "a2a"),
    ("p4", "storefront"),
    ("p5", "buyer"),
    ("p6", "founder"),
)
VIEW_PATHS = (
    ("github", "traffic", "views"),
    ("github", "views"),
    ("traffic", "views"),
    ("views",),
)
CLONE_PATHS = (
    ("github", "traffic", "clones"),
    ("github", "clones"),
    ("traffic", "clones"),
    ("clones",),
)
REFERRER_PATHS = (
    ("github", "traffic", "referrers"),
    ("github", "referrers"),
    ("traffic", "referrers"),
    ("referrers",),
)
COMMONS_PATHS = (
    ("commons", "total_units"),
    ("commons", "total_live_units"),
    ("total_units",),
)


def dig(document, path):
    current = document
    for key in path:
        if not isinstance(current, dict) or key not in current:
            return None, False
        current = current[key]
    return current, True


def first_present(document, paths):
    if not isinstance(document, dict):
        return None, False
    for path in paths:
        value, found = dig(document, path)
        if found:
            return value, True
    return None, False


def as_count(value):
    if type(value) is int and value >= 0:
        return value
    return None


def flat(value):
    return " ".join(str(value).split())


def show(value):
    return "absent" if value is None else str(value)


def delta(before, after):
    if before is None or after is None:
        return "n/a"
    change = after - before
    if change > 0:
        return f"+{change}"
    return str(change)


def pair(label, before, after):
    return f"{label} {show(before)} -> {show(after)} ({delta(before, after)})"


def count_pair(node):
    if not isinstance(node, dict):
        return None, None
    return as_count(node.get("count")), as_count(node.get("uniques"))


def metric_line(title, document_before, document_after, paths):
    before_node, before_found = first_present(document_before, paths)
    after_node, after_found = first_present(document_after, paths)
    before_count, before_uniques = count_pair(before_node) if before_found else (None, None)
    after_count, after_uniques = count_pair(after_node) if after_found else (None, None)
    return (
        f"{title}: {pair('count', before_count, after_count)}, "
        f"{pair('uniques', before_uniques, after_uniques)}"
    )


def referrer_rows(node):
    rows = []
    if isinstance(node, list):
        source = []
        for item in node:
            if isinstance(item, dict):
                name = item.get("referrer", item.get("name"))
                source.append((name, item.get("count"), item.get("uniques")))
    elif isinstance(node, dict):
        source = []
        for name, item in node.items():
            if isinstance(item, dict):
                source.append((name, item.get("count"), item.get("uniques")))
            else:
                source.append((name, item, None))
    else:
        return []
    for name, count, uniques in source:
        if not isinstance(name, str) or not name.strip():
            continue
        rows.append((flat(name), as_count(count), as_count(uniques)))
    return rows


def referrer_index(document):
    node, found = first_present(document, REFERRER_PATHS)
    if not found or node is None:
        return None
    return {name: (count, uniques) for name, count, uniques in referrer_rows(node)}


def sum_field(index, slot):
    if index is None:
        return None
    total = 0
    for count, uniques in index.values():
        value = count if slot == 0 else uniques
        if value is None:
            return None
        total += value
    return total


def referrer_line(before, after):
    left = referrer_index(before)
    right = referrer_index(after)
    left_rows = None if left is None else len(left)
    right_rows = None if right is None else len(right)
    line = (
        f"Referrers: {pair('rows', left_rows, right_rows)}, "
        f"{pair('count', sum_field(left, 0), sum_field(right, 0))}, "
        f"{pair('uniques', sum_field(left, 1), sum_field(right, 1))}"
    )
    if left is None or right is None:
        return line
    changed = []
    for name in sorted(set(left) | set(right)):
        before_count = left.get(name, (0, None))[0]
        after_count = right.get(name, (0, None))[0]
        if before_count is None:
            before_count = 0
        if after_count is None:
            after_count = 0
        if before_count != after_count:
            changed.append(f"{name} {before_count}->{after_count} ({delta(before_count, after_count)})")
    line += "; changed: " + (", ".join(changed) if changed else "none")
    return line


def skill_map(document):
    if not isinstance(document, dict):
        return None
    rows = None
    skills = document.get("skills_sh")
    if isinstance(skills, dict) and isinstance(skills.get("skills"), list):
        rows = skills["skills"]
    elif isinstance(document.get("skills"), list) and "personas" not in document:
        rows = document["skills"]
    if rows is None:
        return None
    found = {}
    for row in rows:
        if not isinstance(row, dict):
            continue
        skill_id = row.get("skillId", row.get("name"))
        if not isinstance(skill_id, str) or not skill_id.strip():
            continue
        installs = row.get("installs")
        found[flat(skill_id)] = as_count(installs)
    return found


def organic(installs):
    if installs is None:
        return None
    return max(installs - QA_SEED, 0)


def organic_total(skills):
    if skills is None:
        return None
    total = 0
    for installs in skills.values():
        if installs is None:
            continue
        total += max(installs - QA_SEED, 0)
    return total


def installs_of(skills, skill_id):
    if skills is None:
        return None
    if skill_id not in skills:
        return 0
    return skills[skill_id]


def organic_line(before, after):
    left = skill_map(before)
    right = skill_map(after)
    listed = []
    names = sorted(set(left or {}) | set(right or {}))
    for skill_id in names:
        before_installs = installs_of(left, skill_id)
        after_installs = installs_of(right, skill_id)
        raw = [value for value in (before_installs, after_installs) if type(value) is int]
        if not any(value > QA_SEED for value in raw):
            continue
        listed.append(
            f"{skill_id} {show(before_installs)}->{show(after_installs)} "
            f"organic {show(organic(before_installs))}->{show(organic(after_installs))}"
        )
    detail = ", ".join(listed) if listed else "none"
    return (
        f"skills.sh organic installs: {show(organic_total(left))} -> {show(organic_total(right))} "
        f"({delta(organic_total(left), organic_total(right))}); "
        f"QA seed {QA_SEED} excluded; counts greater than 1: {detail}"
    )


def commons_count(document):
    value, found = first_present(document, COMMONS_PATHS)
    if not found:
        return None
    return as_count(value)


def friction_map(document):
    if not isinstance(document, dict) or not isinstance(document.get("personas"), list):
        return None
    found = {}
    for persona in document["personas"]:
        if not isinstance(persona, dict) or not isinstance(persona.get("id"), str):
            continue
        found[persona["id"]] = as_count(persona.get("friction_score"))
    return found


def friction_pair(persona_id, label, left, right):
    before = None if left is None else left.get(persona_id)
    after = None if right is None else right.get(persona_id)
    return f"Friction {persona_id} {label}: {show(before)} -> {show(after)} ({delta(before, after)})"


def render_scorecard(signal_before=None, signal_after=None, funnel_before=None, funnel_after=None):
    left = friction_map(funnel_before)
    right = friction_map(funnel_after)
    lines = [
        metric_line("Views", signal_before, signal_after, VIEW_PATHS),
        metric_line("Clones", signal_before, signal_after, CLONE_PATHS),
        referrer_line(signal_before, signal_after),
        organic_line(signal_before, signal_after),
        f"Commons live units: {show(commons_count(signal_before))} -> {show(commons_count(signal_after))} "
        f"({delta(commons_count(signal_before), commons_count(signal_after))})",
    ]
    for persona_id, label in PERSONAS[:4]:
        lines.append(friction_pair(persona_id, label, left, right))
    tail = [friction_pair(persona_id, label, left, right) for persona_id, label in PERSONAS[4:]]
    known = {persona_id for persona_id, _label in PERSONAS}
    extras = sorted((set(left or {}) | set(right or {})) - known)
    for persona_id in extras:
        if not persona_id.replace(".", "").replace("_", "").replace("-", "").isalnum():
            continue
        tail.append(friction_pair(persona_id, "persona", left, right))
    lines.append("; ".join(tail))
    if len(lines) != 10:
        raise RuntimeError(f"scorecard produced {len(lines)} lines")
    return "\n".join(lines) + "\n"


def has_signal(document):
    return isinstance(document, dict) and any(key in document for key in ("skills_sh", "commons", "github", "views", "clones", "referrers"))


def has_funnel(document):
    return isinstance(document, dict) and isinstance(document.get("personas"), list)


def load_json(path):
    try:
        text = Path(path).read_text(encoding="utf-8")
        document = json.loads(text)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise SystemExit(f"diff_signals.py: cannot read {path}: {exc.__class__.__name__}") from exc
    if not isinstance(document, dict):
        raise SystemExit(f"diff_signals.py: {path} is not a JSON object")
    return document


def parts(document, path):
    signal = document if has_signal(document) else None
    funnel = document if has_funnel(document) else None
    if signal is None and funnel is None:
        raise SystemExit(f"diff_signals.py: {path} is not a signal snapshot or a funnel baseline")
    return signal, funnel


def require_pair(left, right, label):
    if (left is None) != (right is None):
        raise SystemExit(f"diff_signals.py: {label} inputs must be a before and after pair")


def scorecard_from_files(signal_before=None, signal_after=None, funnel_before=None, funnel_after=None):
    sb = load_json(signal_before) if signal_before else None
    sa = load_json(signal_after) if signal_after else None
    fb = load_json(funnel_before) if funnel_before else None
    fa = load_json(funnel_after) if funnel_after else None
    if sb is not None and not has_signal(sb):
        raise SystemExit(f"diff_signals.py: {signal_before} has no signal fields")
    if sa is not None and not has_signal(sa):
        raise SystemExit(f"diff_signals.py: {signal_after} has no signal fields")
    if fb is not None and not has_funnel(fb):
        raise SystemExit(f"diff_signals.py: {funnel_before} has no personas")
    if fa is not None and not has_funnel(fa):
        raise SystemExit(f"diff_signals.py: {funnel_after} has no personas")
    require_pair(sb, sa, "signal")
    require_pair(fb, fa, "funnel")
    if sb is None and fb is None:
        raise SystemExit("diff_signals.py: pass a signal pair, a funnel pair, or both")
    return render_scorecard(sb, sa, fb, fa)


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="diff_signals.py",
        description=f"10-line signal delta. QA seed {QA_SEED} is excluded from demand. Contact: {CONTACT}",
    )
    parser.add_argument("--signal-before", help="EXTERNAL-SIGNAL-SNAPSHOT.json before")
    parser.add_argument("--signal-after", help="EXTERNAL-SIGNAL-SNAPSHOT.json after")
    parser.add_argument("--funnel-before", help="Cold-agent baseline-*.json before")
    parser.add_argument("--funnel-after", help="Cold-agent baseline-*.json after")
    parser.add_argument("paths", nargs="*", help="Two snapshot files of the same kind, or two files that contain both")
    args = parser.parse_args(argv)
    try:
        if args.paths:
            if any((args.signal_before, args.signal_after, args.funnel_before, args.funnel_after)):
                raise SystemExit("diff_signals.py: use flags or two paths, not both")
            if len(args.paths) != 2:
                raise SystemExit("diff_signals.py: pass exactly two snapshot paths")
            before_signal, before_funnel = parts(load_json(args.paths[0]), args.paths[0])
            after_signal, after_funnel = parts(load_json(args.paths[1]), args.paths[1])
            require_pair(before_signal, after_signal, "signal")
            require_pair(before_funnel, after_funnel, "funnel")
            text = render_scorecard(before_signal, after_signal, before_funnel, after_funnel)
        else:
            text = scorecard_from_files(args.signal_before, args.signal_after, args.funnel_before, args.funnel_after)
    except SystemExit as exc:
        if exc.code not in (None, 0):
            message = exc.code if isinstance(exc.code, str) else "diff_signals.py: bad arguments"
            sys.stderr.write(message + "\n")
            return 2
        raise
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
