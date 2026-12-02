"""Numbers read from the cluster, pure and standard library only, so app/check.py can test them without a cluster or the server.

Disk: a Kubernetes quantity such as `1Gi` to bytes, and how full a volume is. CPU: the kubelet reports a pod's CPU as a counter of core-nanoseconds with
its own timestamp (GET /api/v1/nodes/<node>/proxy/stats/summary); millicores are the change of the counter over the change of the kubelet's clock.
The kubelet refreshes its figures every 10 to 15 s, so a sample that carries the same timestamp keeps the last figure instead of dividing by zero."""
import re
from datetime import datetime

_UNITS = {"Ki": 1024, "Mi": 1024 ** 2, "Gi": 1024 ** 3, "Ti": 1024 ** 4, "k": 1000, "M": 1000 ** 2, "G": 1000 ** 3, "T": 1000 ** 4, "": 1}


def parse_quantity(q):
    """`1Gi`, `500Mi`, `2G`, `1024` as bytes; None for anything else."""
    m = re.fullmatch(r"(\d+(?:\.\d+)?)(Ki|Mi|Gi|Ti|k|M|G|T)?", str(q or "").strip())
    return int(float(m.group(1)) * _UNITS[m.group(2) or ""]) if m else None


def disk_percent(used, capacity):
    """How full a volume is, one decimal; None when either number is missing or the capacity is not positive."""
    if used is None or not capacity or capacity <= 0:
        return None
    return round(100.0 * used / capacity, 1)


def _epoch(ts):
    """A kubelet timestamp (`2026-12-02T22:00:00Z`, maybe with fractions) as epoch seconds; None when unreadable."""
    try:
        s = re.sub(r"(\.\d{6})\d+", r"\1", str(ts)).replace("Z", "+00:00")
        return datetime.fromisoformat(s).timestamp()
    except ValueError:
        return None


def parse_summary(summary):
    """From a stats summary: ({(namespace, pod): {"uid", "ts", "nano"}} for the `postgres` container of each pod, {"cpu_m", "mem"} of the node)."""
    pods = {}
    for p in (summary or {}).get("pods", []):
        ref = p.get("podRef", {})
        c = next((c for c in p.get("containers", []) if c.get("name") == "postgres"), None)
        if not c or "usageCoreNanoSeconds" not in c.get("cpu", {}):
            continue
        ts = _epoch(c["cpu"].get("time"))
        if ts is not None:
            pods[(ref.get("namespace", ""), ref.get("name", ""))] = {"uid": ref.get("uid", ""), "ts": ts, "nano": int(c["cpu"]["usageCoreNanoSeconds"])}
    n = (summary or {}).get("node", {})
    node = {"cpu_m": round(n.get("cpu", {}).get("usageNanoCores", 0) / 1e6), "mem": int(n.get("memory", {}).get("workingSetBytes", 0))} if n else None
    return pods, node


def advance_cpu(prev, cur):
    """(new state, millicores or None) after a new sample `cur` = {"uid", "ts", "nano"}. None on a first sample, a new pod (other uid), a restart (the
    counter went down) or a clock that went back; the same timestamp keeps the last figure."""
    if not prev or prev["uid"] != cur["uid"] or cur["ts"] < prev["ts"] or cur["nano"] < prev["nano"]:
        return dict(cur), None
    if cur["ts"] == prev["ts"]:
        return prev, prev.get("m")
    m = round((cur["nano"] - prev["nano"]) / (cur["ts"] - prev["ts"]) / 1e6)
    return {**cur, "m": m}, m
