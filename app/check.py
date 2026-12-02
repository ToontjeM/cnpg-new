#!/usr/bin/env python3
"""Consistency check for the tutorial content. Standard library only. Run from anywhere: python3 app/check.py

It imports content.py (no cluster needed) and fails when the step wiring is broken: duplicate step ids, a NEEDS or
STEP_RULES entry for a step that does not exist, a NEEDS entry naming a requirement missing from REQS, a REQS pointer to
a step that does not exist, a step without the required keys, or a "step N.N" mention in the text that points nowhere.
"""
import os
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import content  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REQUIRED = {"id", "title", "why", "cmd"}


def version_copies():
    """config.env owns the PostgreSQL image tags. Any other source file that types one of them has a copy that will go stale."""
    tags = [content.PG_FROM_TAG, content.PG_MINOR_TAG, content.PG_TO_TAG]
    skip = {os.path.join(ROOT, "config.env"), os.path.abspath(__file__)}
    files = []
    for d, ext in ((ROOT, (".sh",)), (os.path.join(ROOT, "app"), (".py", ".sh", ".js")), (os.path.join(ROOT, "app", "static"), (".js", ".html")), (os.path.join(ROOT, "manifests"), (".yaml", ".yml"))):
        if os.path.isdir(d):
            files += [os.path.join(d, f) for f in os.listdir(d) if f.endswith(ext)]
    out = []
    for f in sorted(set(files) - skip):
        text = open(f, encoding="utf-8", errors="replace").read()
        out += [f"{os.path.relpath(f, ROOT)} types the image tag {tag}: take it from config.env" for tag in tags if re.search(rf"(?<![\d.]){re.escape(tag)}(?![\d])", text)]
    return out


def problems():
    tabs = content.all_tabs()
    steps = [s for t in tabs for s in t["steps"]]
    ids = [s["id"] for s in steps]
    out = []
    out += [f"duplicate step id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    out += [f"step {s.get('id', '?')} lacks {sorted(REQUIRED - s.keys())}" for s in steps if REQUIRED - s.keys()]
    out += [f"NEEDS names step {k}, which does not exist" for k in content.NEEDS if k not in ids]
    out += [f"STEP_RULES names step {k}, which does not exist" for k in content.STEP_RULES if k not in ids]
    out += [f"NEEDS[{s}] names requirement {k}, which is not in REQS"
            for s, ks in content.NEEDS.items() for k in ks if k not in content.REQS]
    out += [f"REQS[{k}] points to step {v[2]}, which does not exist"
            for k, v in content.REQS.items() if isinstance(v[2], str) and v[2] not in ids]
    for s in steps:  # "step 2.5" inside a step's text must point at a real step
        text = " ".join(str(s.get(k, "")) for k in ("why", "note", "cmd"))
        out += [f"step {s['id']} mentions step {m}, which does not exist" for m in re.findall(r"[Ss]teps? (\d+\.\d+)", text) if m not in ids]
    out += [f"tab {t.get('id', '?')} lacks {sorted({'id', 'nav', 'icon', 'eyebrow', 'title', 'lede', 'concepts', 'docs', 'steps'} - t.keys())}"
            for t in tabs if {"id", "nav", "icon", "eyebrow", "title", "lede", "concepts", "docs", "steps"} - t.keys()]
    out += version_copies()
    return out, len(steps), len(tabs)


if __name__ == "__main__":
    found, n_steps, n_tabs = problems()
    for p in found:
        print("FAIL", p)
    print(f"{n_tabs} tabs, {n_steps} steps: " + ("OK" if not found else f"{len(found)} problem(s)"))
    sys.exit(1 if found else 0)
