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
import kube_stats  # noqa: E402
import writer  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

REQUIRED = {"id", "title", "why", "cmd", "what"}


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


def stats_problems():
    """app/kube_stats.py: quantities, disk percentage and the CPU rules (None on a first sample, a restart, a new pod; same stamp keeps the figure)."""
    k = kube_stats
    out = []
    eq = [("1Gi", k.parse_quantity("1Gi"), 1073741824), ("500Mi", k.parse_quantity("500Mi"), 524288000), ("2G", k.parse_quantity("2G"), 2000000000),
          ("junk", k.parse_quantity("junk"), None), ("None", k.parse_quantity(None), None),
          ("41.3 percent", k.disk_percent(443453644, 1073741824), 41.3), ("no capacity", k.disk_percent(5, 0), None), ("no size", k.disk_percent(None, 100), None)]
    out += [f"kube_stats: {name} gave {got}, expected {want}" for name, got, want in eq if got != want]
    a = {"uid": "u1", "ts": 100.0, "nano": 1_000_000_000}
    s1, m1 = k.advance_cpu(None, a)
    s2, m2 = k.advance_cpu(s1, {"uid": "u1", "ts": 110.0, "nano": 1_000_000_000 + 1_500_000_000})       # 1.5 core-seconds in 10 s = 150m
    s3, m3 = k.advance_cpu(s2, {"uid": "u1", "ts": 110.0, "nano": 9_000_000_000})                      # same stamp: keep the last figure
    s4, m4 = k.advance_cpu(s3, {"uid": "u1", "ts": 120.0, "nano": 100})                                # the counter went down: a restart
    s5, m5 = k.advance_cpu(s2, {"uid": "u2", "ts": 120.0, "nano": 5_000_000_000})                      # another pod under the same name
    s6, m6 = k.advance_cpu(s2, {"uid": "u1", "ts": 90.0, "nano": 5_000_000_000})                       # the clock went back
    got = [m1, m2, m3, m4, m5, m6]
    if got != [None, 150, 150, None, None, None]:
        out.append(f"kube_stats.advance_cpu gave {got}, expected [None, 150, 150, None, None, None]")
    summary = {"node": {"cpu": {"usageNanoCores": 678824548}, "memory": {"workingSetBytes": 1757261824}},
               "pods": [{"podRef": {"name": "pg-main-1", "namespace": "demo", "uid": "u1"},
                         "containers": [{"name": "bootstrap"}, {"name": "postgres", "cpu": {"time": "2026-12-02T22:00:00Z", "usageCoreNanoSeconds": 4200}}]},
                        {"podRef": {"name": "other", "namespace": "demo", "uid": "u9"}, "containers": [{"name": "x", "cpu": {"usageCoreNanoSeconds": 1}}]}]}
    pods, node = k.parse_summary(summary)
    if list(pods) != [("demo", "pg-main-1")] or pods[("demo", "pg-main-1")]["nano"] != 4200 or node != {"cpu_m": 679, "mem": 1757261824}:
        out.append(f"kube_stats.parse_summary gave {pods} and {node}")
    ev = [{"lastTimestamp": "2026-12-02T22:00:07Z", "type": "Normal", "reason": "Scheduled", "message": "<img src=x onerror=alert(1)>", "involvedObject": {"kind": "Pod", "name": "pg-main-1"}},
          {"lastTimestamp": "2026-12-02T21:59:58Z", "type": "Warning", "reason": "Failed", "message": "x" * 400, "count": 3, "involvedObject": {"kind": "Pod", "name": "pg-main-2"}},
          {"reason": "NoTime", "message": "m"}]
    zero = k._epoch("2026-12-02T22:00:00Z")
    rows = k.event_rows(ev, zero, limit=2)
    if [r["reason"] for r in rows] != ["Scheduled", "Failed"] or [r["elapsed"] for r in rows] != [7, -2]:
        out.append(f"kube_stats.event_rows: newest first, elapsed 7 and -2 expected, got {[(r['reason'], r['elapsed']) for r in rows]}")
    if len(rows[1]["message"]) != 300 or rows[1]["count"] != 3 or rows[0]["message"] != ev[0]["message"]:
        out.append("kube_stats.event_rows: messages are cut at 300 characters and otherwise unchanged (the page escapes them)")
    if k.event_rows(ev, None)[0]["elapsed"] is not None or k.event_rows([ev[2]], zero)[0]["elapsed"] is not None:
        out.append("kube_stats.event_rows: no zero or no time must give elapsed None")
    dep = [{"metadata": {"namespace": "cnpg-system", "name": "cnpg-controller-manager", "creationTimestamp": "2026-12-02T22:00:00Z"}}]
    if k.started_at(dep, "cnpg-system", "cnpg-controller-manager") != zero or k.started_at([], "cnpg-system", "cnpg-controller-manager") is not None:
        out.append("kube_stats.started_at: the Deployment's creation time, or None")
    return out


def writer_problems():
    """The writer's counter line: the parser cases, and the one unavoidable copy of the format (step 2.5 prints it, writer.py reads it)."""
    out = []
    ok_line = "12:00:01  100001 rows, written on 10.244.1.9  ok=5 failed=0 down=0.0 gap=0.0 max=0.6"
    bad_line = "12:00:09  psql: error: connection refused  ok=5 failed=3 down=7.4 gap=0.0 max=7.4"
    cases = [("a success line", writer.parse_line(ok_line), {"ok": 5, "failed": 0, "down": 0.0, "gap": 0.0, "max": 0.6}),
             ("a failure line", writer.parse_line(bad_line), {"ok": 5, "failed": 3, "down": 7.4, "gap": 0.0, "max": 7.4}),
             ("a line without counters", writer.parse_line("12:00:01  100001 rows, written on 10.244.1.9"), None),
             ("a truncated line", writer.parse_line("12:00:01  x  ok=5 failed=3 down=7."), None),
             ("nothing", writer.parse_line(""), None)]
    out += [f"writer.parse_line gives {got} for {name}, expected {want}" for name, got, want in cases if got != want]
    fresh, stale = {"line": bad_line, "since": 100.0}, {"line": ok_line, "since": 100.0}
    v = writer.view(fresh, 105.0)
    if not v or v["state"] != "down":
        out.append("a fresh line with down=7.4 must be state down")
    v = writer.view({"line": ok_line, "since": 100.0}, 105.0)
    if not v or v["state"] != "writing":
        out.append("a fresh line with down=0.0 must be state writing")
    if writer.view(stale, 100.0 + writer.STALE_AFTER + 1) is not None:
        out.append("a line that has not changed for longer than STALE_AFTER must give no state")
    if writer.advance({"line": ok_line, "since": 100.0}, ok_line, 150.0)["since"] != 100.0 or writer.advance({"line": ok_line, "since": 100.0}, bad_line, 150.0)["since"] != 150.0:
        out.append("writer.advance must move `since` only when the line changes")
    cmd = next((s["cmd"] for t in content.all_tabs() for s in t["steps"] if s["id"] == "2.5"), "")
    echo = next((l for l in cmd.splitlines() if 'echo "$(date +%T)' in l), "")      # the line the writer prints for every attempt
    out += [f"step 2.5 does not print {k}= on its per-attempt line, which app/writer.py reads" for k in writer.KEYS if f"{k}=" not in echo]
    return out


def problems():
    tabs = content.all_tabs()
    steps = [s for t in tabs for s in t["steps"]]
    ids = [s["id"] for s in steps]
    out = []
    out += [f"duplicate step id {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    out += [f"step {s.get('id', '?')} lacks {sorted(REQUIRED - s.keys())}" for s in steps if REQUIRED - s.keys()]
    out += [f"step {s['id']}: `what` must be one non-empty line, got {s['what']!r}" for s in steps if "what" in s and (not str(s["what"]).strip() or "\n" in str(s["what"]))]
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
    out += writer_problems()
    out += stats_problems()
    return out, len(steps), len(tabs)


if __name__ == "__main__":
    found, n_steps, n_tabs = problems()
    for p in found:
        print("FAIL", p)
    print(f"{n_tabs} tabs, {n_steps} steps: " + ("OK" if not found else f"{len(found)} problem(s)"))
    sys.exit(1 if found else 0)
