"""Numbers read from the cluster, pure and standard library only, so app/check.py can test them without a cluster or the server.

Events: the newest Kubernetes events as rows, and when the demo started."""
import re
from datetime import datetime


def _epoch(ts):
    """A kubelet timestamp (`2026-12-02T22:00:00Z`, maybe with fractions) as epoch seconds; None when unreadable."""
    try:
        s = re.sub(r"(\.\d{6})\d+", r"\1", str(ts)).replace("Z", "+00:00")
        return datetime.fromisoformat(s).timestamp()
    except ValueError:
        return None


def event_rows(events, zero, limit=40):
    """The newest `limit` Kubernetes events, newest first, as plain rows for the page. `elapsed` is whole seconds from `zero` (epoch seconds; negative
    before it; None when there is no zero or the event has no readable time). Text is passed through unchanged: the page must escape it."""
    rows = []
    for e in events or []:
        stamp = e.get("lastTimestamp") or e.get("eventTime") or e.get("firstTimestamp") or (e.get("metadata") or {}).get("creationTimestamp")
        t = _epoch(stamp) if stamp else None
        obj = e.get("involvedObject") or {}
        rows.append({"t": t, "elapsed": int(t - zero) if (t is not None and zero is not None) else None, "type": e.get("type", ""), "reason": e.get("reason", ""),
                     "kind": obj.get("kind", ""), "name": obj.get("name", ""), "message": str(e.get("message", ""))[:300], "count": e.get("count") or 1})
    rows.sort(key=lambda r: r["t"] if r["t"] is not None else 0, reverse=True)
    return rows[:limit]


def started_at(deployments, namespace, name):
    """When a Deployment was created, as epoch seconds, or None. The demo's clock starts when the operator is installed: no progress is stored."""
    for d in deployments or []:
        md = d.get("metadata", {})
        if md.get("namespace") == namespace and md.get("name") == name:
            return _epoch(md.get("creationTimestamp"))
    return None
