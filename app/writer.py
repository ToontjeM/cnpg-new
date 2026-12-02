"""The app-writer's counter line (step 2.5), read from its log: parse it and say what it means.

Pure and standard library only, so app/check.py can import it without starting the server. The writer prints one line per attempt that ends in
`ok=N failed=N down=S gap=S max=S` (seconds with one decimal; down = time since the last successful write, gap = the last outage of 2 s or more,
max = the longest outage so far). A sample is trusted only while its line keeps changing: a pod that stopped logging must not look healthy."""
import re

KEYS = ("ok", "failed", "down", "gap", "max")                      # step 2.5 prints exactly these, in this order, at the end of the line
LINE = re.compile(r"\sok=(\d+) failed=(\d+) down=(\d+(?:\.\d)?) gap=(\d+(?:\.\d)?) max=(\d+(?:\.\d)?)\s*$")
DOWN_AFTER = 3.0      # seconds without a successful write before the pill says "no writes for N s"
STALE_AFTER = 12.0    # a line that has not changed for this long says nothing (the writer blocks at most about 5 s on one attempt)


def parse_line(text):
    """The counters in a log line as a dict, or None when the line has none (an old writer, a partial line, garbage)."""
    m = LINE.search(text or "")
    if not m:
        return None
    ok, failed, down, gap, mx = m.groups()
    return {"ok": int(ok), "failed": int(failed), "down": float(down), "gap": float(gap), "max": float(mx)}


def advance(prev, line, now):
    """The new sample after reading `line` at monotonic time `now`: `since` moves only when the line differs from the previous one."""
    if prev and prev.get("line") == line:
        return prev
    return {"line": line, "since": now}


def view(sample, now):
    """What the page may show, or None: counters plus a state, `writing` or `down`. Stale or unparsable samples give None, never `writing`."""
    if not sample or "since" not in sample or now - sample["since"] > STALE_AFTER:
        return None
    c = parse_line(sample.get("line", ""))
    if c is None:
        return None
    c["state"] = "down" if c["down"] >= DOWN_AFTER else "writing"
    return c
