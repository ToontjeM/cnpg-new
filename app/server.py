#!/usr/bin/env python3
"""CloudNativePG Studio: tutorial server.

Serves the web UI, runs the commands you see in each step (what the browser shows is exactly what executes),
and keeps a live picture of the kind cluster for the "Live cluster" panel. Nothing about progress is stored:
"done" is derived from the live cluster, so the UI always reflects reality.

Standard library only. It talks to Kubernetes through `kubectl proxy` for the cheap, frequent reads and runs
`kubectl` itself for everything a step does. Listens on 127.0.0.1 only.
"""
import json
import os
import re
import signal
import socket
import subprocess
import threading
import time
import codecs
import base64
import fcntl
import pty
import pwd
import shlex
import shutil
import tempfile
import select
import struct
import termios
import mimetypes
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
import urllib.request
import urllib.error

import content
import kube_stats
import writer

HERE = os.path.dirname(os.path.abspath(__file__))
DEMO = os.path.dirname(HERE)
STATIC = os.path.join(HERE, "static")
PORT = int(os.environ.get("UI_PORT", "8090"))
RUSTFS_PORT = int(os.environ.get("RUSTFS_CONSOLE_PORT", "9001"))     # the host port of the RustFS console forward
KUBECONFIG = os.path.join(DEMO, "state", "kubeconfig")   # never an inherited KUBECONFIG: it may point at another project
ENV = {**os.environ, "KUBECONFIG": KUBECONFIG, "NO_COLOR": "1", "TERM": "dumb",
       "PATH": ":".join([os.path.join(DEMO, "app", "bin"), "/opt/homebrew/bin", "/usr/local/bin",
                         os.path.expanduser("~/.local/bin"), os.environ.get("PATH", "")]),
       "PG_HOST_PORT": os.environ.get("PG_HOST_PORT", "15432")}
NS_DEMO, NS_KLIO = "demo", "klio"


def log(msg):
    """One line in state/ui.log (the server's stdout). Callers log only on a change, never once per poll."""
    print(time.strftime("%H:%M:%S"), msg, flush=True)


# ═══════════════════════════ talking to Kubernetes ═══════════════════════════
class Proxy:
    """`kubectl proxy` on a random port: fast JSON reads without spawning kubectl for every poll."""
    def __init__(self):
        self.proc, self.base, self.lock = None, None, threading.Lock()

    def ensure(self):
        with self.lock:
            if self.proc and self.proc.poll() is None and self.base:
                return self.base
            if not os.path.exists(KUBECONFIG):
                return None
            try:
                self.proc = subprocess.Popen(["kubectl", "proxy", "--port=0", "--address=127.0.0.1"], env=ENV,
                                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
                                             start_new_session=True)
                line = self.proc.stdout.readline()
                m = re.search(r"127\.0\.0\.1:(\d+)", line)
                self.base = f"http://127.0.0.1:{m.group(1)}" if m else None
            except Exception:  # noqa: BLE001
                self.base = None
            return self.base

    def get(self, path, timeout=4):
        base = self.ensure()
        if not base:
            raise ConnectionError("no kube proxy")
        for attempt in (1, 2, 3):
            try:
                with urllib.request.urlopen(base + path, timeout=timeout) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                if e.code in (403, 404):
                    return {"items": []}    # CRD not installed yet (or no access): nothing to list
                if (e.code >= 500 or e.code == 429) and attempt < 3:
                    time.sleep(0.3 * attempt)   # 5xx while CRDs are re-created, 429 while the API server is flooded by an operator install: try again
                    continue
                raise

    def get_text(self, path, timeout=3):
        """A plain-text read (a pod's log). Any error, a pod that is still starting included, is None: the caller shows nothing."""
        base = self.ensure()
        if not base:
            return None
        try:
            with urllib.request.urlopen(base + path, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except (urllib.error.URLError, OSError):
            return None

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                os.killpg(self.proc.pid, signal.SIGTERM)
            except Exception:  # noqa: BLE001
                pass


PROXY = Proxy()


def sh(args, timeout=15, stdin=None):
    """Run a command with the demo's kubeconfig. Returns (rc, stdout+stderr)."""
    try:
        p = subprocess.run(args, env=ENV, capture_output=True, text=True, timeout=timeout, input=stdin, cwd=DEMO)
        return p.returncode, (p.stdout or "") + (p.stderr or "")
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    except Exception as e:  # noqa: BLE001
        return 1, str(e)


# ═══════════════════════════ live state ═══════════════════════════
STATE = {"connected": False, "t": 0}
HOLD = {}         # (ns, cluster, replica) -> last peak replication lag, kept a few seconds so a short burst stays visible
HOLD_SECS = 8
PROBES = {}       # "ns/cluster" -> {"t": time, ...}   what Postgres itself says (LSN, replication, archiver)
STORAGE = {"t": 0}
wake = threading.Event()
pool = ThreadPoolExecutor(max_workers=8)

PROBE_SQL = """SELECT json_build_object(
 'lsn', pg_current_wal_lsn()::text,
 'tl', (SELECT timeline_id FROM pg_control_checkpoint()),
 'ver', current_setting('server_version'),
 'repl', (SELECT coalesce(json_agg(json_build_object('app', application_name, 'state', state, 'sync', sync_state,
          'lag', pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn),
          'rlag', (extract(epoch from replay_lag) * 1000)::int)), '[]'::json) FROM pg_stat_replication),
 'arch', (SELECT json_build_object('last', last_archived_wal, 'ok', archived_count, 'failed', failed_count) FROM pg_stat_archiver),
 'rows', (SELECT coalesce(sum(CASE WHEN n_live_tup < 1000000   -- small table: count it, the statistic lags behind (a fresh logical replica reports a fraction)
          THEN (xpath('/row/c/text()', query_to_xml(format('select count(*) as c from %I.%I', schemaname, relname), false, true, '')))[1]::text::bigint
          ELSE n_live_tup END), 0) FROM pg_stat_user_tables))"""


def hold_lag_peaks(ns, cluster, d):
    """Replicas catch up in milliseconds, far faster than we sample. Keep the highest lag seen in the last few seconds
    (bytes behind, and Postgres' own replay_lag in ms) so a burst of writes is visible in the panel instead of always reading 0."""
    now = time.time()
    for r in d.get("repl", []):
        key = (ns, cluster, r["app"])
        cur = (r.get("lag") or 0, r.get("rlag") or 0)
        prev = HOLD.get(key)
        if prev and now - prev["t"] < HOLD_SECS and prev["v"] > cur:
            cur = prev["v"]
        else:
            HOLD[key] = {"v": cur, "t": now}
        r["lag"], r["rlag"] = cur



def probe(ns, cluster, pod):
    rc, out = sh(["kubectl", "-n", ns, "exec", pod, "-c", "postgres", "--", "psql", "-X", "-U", "postgres", "-d", "app", "-Atc", PROBE_SQL], timeout=8)
    if rc != 0 and "does not exist" in out:
        rc, out = sh(["kubectl", "-n", ns, "exec", pod, "-c", "postgres", "--", "psql", "-X", "-U", "postgres", "-d", "postgres", "-Atc", PROBE_SQL], timeout=8)
    if rc == 0:
        try:
            d = json.loads(out.strip().splitlines()[-1])
            d["t"] = time.time()
            hold_lag_peaks(ns, cluster, d)
            PROBES[f"{ns}/{cluster}"] = d
            return
        except Exception:  # noqa: BLE001
            pass
    # keep a stale probe for a few seconds (a failover is not an error), then drop it
    old = PROBES.get(f"{ns}/{cluster}")
    if old and time.time() - old["t"] > 12:
        PROBES.pop(f"{ns}/{cluster}", None)


def probe_storage(state):
    """Sizes of the S3 buckets and of the Klio server's tiers (KiB), measured inside the pods."""
    out = {}
    if any(p["kind"] == "s3" and p["ready"] for p in state["pods"]):
        rc, txt = sh(["kubectl", "-n", "default", "exec", "deploy/rustfs", "-c", "rustfs", "--", "du", "-sk", "/data/barman-bucket", "/data/klio-bucket"], timeout=8)
        for line in txt.splitlines():
            m = re.match(r"(\d+)\s+/data/([\w-]+)", line)
            if m:
                out[m.group(2).replace("-bucket", "")] = int(m.group(1))
    for p in state["pods"]:
        if p["kind"] == "klio" and p["ready"] and p["name"].startswith("klio-server"):
            rc, txt = sh(["kubectl", "-n", NS_KLIO, "exec", p["name"], "--", "du", "-sk", "/data/base", "/data/wal"], timeout=8)
            for line in txt.splitlines():
                m = re.match(r"(\d+)\s+/data/(\w+)", line)
                if m:
                    out["klio_" + m.group(2)] = int(m.group(1))
    out["t"] = time.time()
    STORAGE.clear()
    STORAGE.update(out)


def tag_of(image):
    return (image or "").rsplit(":", 1)[-1] if image and ":" in image.rsplit("/", 1)[-1] else (image or "")


def jl(s, default=None):
    try:
        return json.loads(s)
    except Exception:  # noqa: BLE001
        return default


def ago(ts):
    if not ts:
        return ""
    try:
        t = time.mktime(time.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S")) - time.timezone
    except Exception:  # noqa: BLE001
        return ""
    d = max(0, int(time.time() - t))
    return f"{d}s ago" if d < 90 else f"{d // 60}m ago" if d < 5400 else f"{d // 3600}h ago"


def app_target(deploys):
    """Which host the demo's writer application connects to (psql -h <host>, or PGHOST): the pooler or the -rw service."""
    for d in deploys:
        if d["metadata"]["namespace"] == NS_DEMO and d["metadata"]["name"] == "app-writer":
            for c in d["spec"]["template"]["spec"].get("containers", []):
                env = {e["name"]: e.get("value", "") for e in c.get("env", [])}
                m = re.search(r"-h\s+([\w.-]+)", " ".join((c.get("command") or []) + (c.get("args") or [])))
                host = (m.group(1) if m else env.get("PGHOST", "")).split(".")[0]
                if host:
                    return {"host": host}
    return None


def store_chips(stores_j):
    """The ObjectStores for the Platform strip: name, the bucket and the endpoint they really point at (not a name typed into the page)."""
    out = []
    for o in stores_j:
        conf = (o.get("spec") or {}).get("configuration") or {}
        path = str(conf.get("destinationPath") or "")
        bucket = path.split("//", 1)[1].split("/", 1)[0] if "//" in path else ""
        out.append({"name": o["metadata"]["name"], "bucket": bucket, "endpoint": str(conf.get("endpointURL") or "")})
    return sorted(out, key=lambda s: s["name"])


def build_state():
    g = PROXY.get
    nodes_j = g("/api/v1/nodes")["items"]
    pods_j = g("/api/v1/pods")["items"]
    pvcs_j = g("/api/v1/persistentvolumeclaims")["items"]
    clusters_j = g("/apis/postgresql.cnpg.io/v1/clusters")["items"]
    backups_j = g("/apis/postgresql.cnpg.io/v1/backups")["items"]
    sched_j = g("/apis/postgresql.cnpg.io/v1/scheduledbackups")["items"]
    poolers_j = g("/apis/postgresql.cnpg.io/v1/poolers")["items"]
    catalogs_j = g("/apis/postgresql.cnpg.io/v1/clusterimagecatalogs")["items"]
    databases_j = g("/apis/postgresql.cnpg.io/v1/databases")["items"]
    subs_j = g("/apis/postgresql.cnpg.io/v1/subscriptions")["items"]
    stores_j = g("/apis/barmancloud.cnpg.io/v1/objectstores")["items"]
    servers_j = g("/apis/klio.cnpg.io/v1alpha1/servers")["items"]
    pcfg_j = g("/apis/klio.cnpg.io/v1alpha1/pluginconfigurations")["items"]
    deploys_j = g("/apis/apps/v1/deployments")["items"]
    events_j = g(f"/api/v1/namespaces/{NS_DEMO}/events")["items"]
    certs_j = g("/apis/cert-manager.io/v1/certificates")["items"]
    secrets_j = g(f"/api/v1/namespaces/{NS_DEMO}/secrets")["items"]
    svcs_j = g(f"/api/v1/namespaces/{NS_DEMO}/services")["items"]
    ksecrets_j = g(f"/api/v1/namespaces/{NS_KLIO}/secrets")["items"]

    nodes = []
    for n in sorted(nodes_j, key=lambda n: n["metadata"]["name"]):
        lab = n["metadata"].get("labels", {})
        kind = "control" if "node-role.kubernetes.io/control-plane" in lab else lab.get("workload", "worker")
        ready = any(c["type"] == "Ready" and c["status"] == "True" for c in n["status"].get("conditions", []))
        nodes.append({"name": n["metadata"]["name"], "short": n["metadata"]["name"].replace("cnpg-demo-", "") or "node",
                      "kind": kind, "ready": ready, "zone": lab.get("topology.kubernetes.io/zone", "")})

    pods = []
    for p in pods_j:
        ns, md, sp, st = p["metadata"]["namespace"], p["metadata"], p["spec"], p["status"]
        lab = md.get("labels", {})
        if ns in ("kube-system", "local-path-storage", "cert-manager"):
            continue
        if lab.get("cnpg.io/podRole") == "instance":
            kind = "pg"
        elif lab.get("cnpg.io/jobRole"):
            kind = "job"
        elif lab.get("cnpg.io/poolerName"):
            kind = "pooler"
        elif ns == NS_KLIO or "klio.cnpg.io/klio-server" in lab:
            kind = "klio"
        elif ns == "cnpg-system":
            kind = "operator"
        elif ns == "default" and md["name"].startswith("rustfs"):
            kind = "s3"
        elif ns == NS_DEMO and lab.get("app") == "app-writer":
            kind = "app"
        else:
            continue
        cs = st.get("containerStatuses", [])
        ready = st.get("phase") == "Running" and bool(cs) and all(c.get("ready") for c in cs)
        waiting = next((c["state"]["waiting"]["reason"] for c in cs if c.get("state", {}).get("waiting")), "")
        if not waiting:
            waiting = next((c["state"]["waiting"]["reason"] for c in st.get("initContainerStatuses", []) if c.get("state", {}).get("waiting")), "")
        deleting = bool(md.get("deletionTimestamp"))
        img = next((c["image"] for c in sp.get("containers", []) if c["name"] in ("postgres", "klio-server", "server")), (sp.get("containers") or [{}])[0].get("image", ""))
        sidecars = [c["name"] for c in sp.get("containers", []) if c["name"] != "postgres"] if kind == "pg" else []
        status = "Terminating" if deleting else (waiting or st.get("phase", ""))
        if kind in ("operator", "klio", "s3", "app", "pooler", "job"):
            sub = {"cnpg-controller-manager": "cnpg", "barman-cloud": "barman", "klio-operator": "klio-op"}
            name = md["name"]
            lab_kind = next((v for k, v in sub.items() if name.startswith(k)), "")
        else:
            lab_kind = ""
        pods.append({"ns": ns, "name": md["name"], "node": sp.get("nodeName", ""), "phase": st.get("phase", ""), "ready": ready, "deleting": deleting,
                     "status": status, "kind": kind, "sub": lab_kind, "cluster": lab.get("cnpg.io/cluster", ""), "pooler": lab.get("cnpg.io/poolerName", ""),
                     "role": lab.get("cnpg.io/instanceRole", ""), "job": lab.get("cnpg.io/jobRole", ""), "image": tag_of(img),
                     "restarts": sum(c.get("restartCount", 0) for c in cs), "sidecars": sidecars,
                     "ext": [v["name"].removeprefix("ext-") for v in sp.get("volumes", []) if v.get("image") and v["name"].startswith("ext-")] if kind == "pg" else [],   # extensions mounted as image volumes
                     "created": md.get("creationTimestamp", "")})

    pvcs = [{"ns": v["metadata"]["namespace"], "name": v["metadata"]["name"], "cluster": v["metadata"].get("labels", {}).get("cnpg.io/cluster", ""),
             "size": v["spec"]["resources"]["requests"].get("storage", ""), "bound": v["status"].get("phase") == "Bound",
             "node": v["metadata"].get("annotations", {}).get("volume.kubernetes.io/selected-node", "")} for v in pvcs_j
            if v["metadata"].get("labels", {}).get("cnpg.io/cluster")]

    # recovery window per Barman server folder: the plugin reports it on the ObjectStore, not on the Cluster
    windows = {(o["metadata"]["namespace"], o["metadata"]["name"], srv): w
               for o in stores_j for srv, w in (o.get("status", {}).get("serverRecoveryWindow") or {}).items()}
    clusters = []
    for c in clusters_j:
        md, sp, st = c["metadata"], c["spec"], c.get("status", {})
        ns, name = md["namespace"], md["name"]
        ann = md.get("annotations", {})
        plugs = [p["name"] for p in sp.get("plugins", [])]
        method = "klio" if any(p.startswith("klio") for p in plugs) else "barman" if any(p.startswith("barman") for p in plugs) else "none"
        # where a recovery reads from, even when the new cluster has no backup plugin of its own (a Klio restore does not)
        srcp = [(x.get("plugin") or {}).get("name", "") for x in sp.get("externalClusters", [])]
        source = "klio" if any(n.startswith("klio") for n in srcp) else "barman" if any(n.startswith("barman") for n in srcp) else "none"
        # a Klio recovery reads Tier 1 (the server's own volumes), or Tier 2 (S3) when its PluginConfiguration enables recovery from it
        refs = {(x.get("plugin") or {}).get("parameters", {}).get("pluginConfigurationRef") for x in sp.get("externalClusters", [])}
        tier = "2" if any((pc.get("spec", {}).get("tier2") or {}).get("enableRecovery") and pc["metadata"]["name"] in refs for pc in pcfg_j) else "1"
        win = {}
        for pl in sp.get("plugins", []):
            if pl["name"].startswith("barman"):
                prm = pl.get("parameters", {})
                win = windows.get((ns, prm.get("barmanObjectName"), prm.get("serverName") or name), {})
        pr = PROBES.get(f"{ns}/{name}")
        if pr and time.time() - pr["t"] > 15:
            pr = None
        conds = {x["type"]: x["status"] for x in st.get("conditions", [])}
        clusters.append({
            "ns": ns, "name": name, "phase": st.get("phase", "Creating"), "reason": st.get("phaseReason", ""),
            "instances": sp.get("instances", 1), "ready": st.get("readyInstances", 0), "primary": st.get("currentPrimary", ""),
            "target": st.get("targetPrimary", ""), "image": tag_of(st.get("image") or sp.get("imageName", "")),
            "method": method, "source": source, "srcTier": tier, "bootstrap": next(iter(sp.get("bootstrap", {"initdb": 1})), "initdb"),
            "fenced": jl(ann.get("cnpg.io/fencedInstances"), []) or [], "hibernated": ann.get("cnpg.io/hibernation") == "on",
            "firstRecov": win.get("firstRecoverabilityPoint", ""), "lastBackup": win.get("lastSuccessfulBackupTime", ""),
            "archiving": conds.get("ContinuousArchiving", ""), "major": (sp.get("imageCatalogRef") or {}).get("major"),
            "wal": pr["lsn"] if pr else "", "tl": pr["tl"] if pr else None, "rows": int(pr["rows"]) if pr else None,
            "repl": pr["repl"] if pr else [], "arch": pr["arch"] if pr else None,
            "ver": pr["ver"].split(" ")[0] if pr else "",
            "ext": [e["name"] for e in (sp.get("postgresql") or {}).get("extensions") or []],   # image-volume extensions the spec asks for
        })

    backups = [{"ns": b["metadata"]["namespace"], "name": b["metadata"]["name"], "cluster": b["spec"]["cluster"]["name"],
                "phase": b.get("status", {}).get("phase", "pending"), "method": (b["spec"].get("pluginConfiguration") or {}).get("name", b["spec"].get("method", "")),
                "started": b.get("status", {}).get("startedAt") or "", "stopped": b.get("status", {}).get("stoppedAt") or "",
                "when": b.get("status", {}).get("stoppedAt") or b.get("status", {}).get("startedAt") or b["metadata"]["creationTimestamp"],
                "ago": ago(b.get("status", {}).get("stoppedAt") or b.get("status", {}).get("startedAt") or b["metadata"]["creationTimestamp"])}
               for b in sorted(backups_j, key=lambda b: b["metadata"]["creationTimestamp"])]
    poolers = [{"ns": x["metadata"]["namespace"], "name": x["metadata"]["name"], "cluster": x["spec"]["cluster"]["name"], "type": x["spec"].get("type", "rw"),
                "instances": x["spec"].get("instances", 1)} for x in poolers_j]
    servers = [{"ns": x["metadata"]["namespace"], "name": x["metadata"]["name"], "mode": x["spec"].get("mode", "standard")} for x in servers_j]

    dep_ok = {f'{d["metadata"]["namespace"]}/{d["metadata"]["name"]}': (d.get("status", {}).get("availableReplicas") or 0) >= 1 for d in deploys_j}
    ops = {"cnpg": dep_ok.get("cnpg-system/cnpg-controller-manager", False),
           "barman": dep_ok.get("cnpg-system/barman-cloud", False),
           "klio": any(k.startswith("cnpg-system/klio") and v for k, v in dep_ok.items()),
           "certmanager": dep_ok.get("cert-manager/cert-manager", False),
           "rustfs": dep_ok.get("default/rustfs", False)}
    names = {"clusters": {c["name"] for c in clusters}, "backups": {b["name"] for b in backups}, "sched": {x["metadata"]["name"] for x in sched_j},
             "poolers": {x["name"] for x in poolers}, "catalogs": {x["metadata"]["name"] for x in catalogs_j}, "stores": {x["metadata"]["name"] for x in stores_j},
             "servers": {x["name"] for x in servers}, "deployments": {k.split("/")[1] for k, v in dep_ok.items() if v}, "secrets": {x["metadata"]["name"] for x in secrets_j}, "klio_secrets": {x["metadata"]["name"] for x in ksecrets_j},
             "certs_ready": {x["metadata"]["name"] for x in certs_j if any(c["type"] == "Ready" and c["status"] == "True" for c in x.get("status", {}).get("conditions", []))},
             "services": {x["metadata"]["name"] for x in svcs_j}}
    # extensions the Database resources have created inside each cluster (CREATE EXTENSION, done by the operator)
    dbext = {}
    for d in databases_j:
        dbext.setdefault(d["spec"]["cluster"]["name"], set()).update(e["name"] for e in d.get("status", {}).get("extensions") or [] if e.get("applied"))
    # logical replication between clusters: the subscriber (to) pulls from the cluster its externalCluster points at (from)
    logical = []
    for sub in subs_j:
        dest = next((c for c in clusters_j if c["metadata"]["name"] == sub["spec"]["cluster"]["name"] and c["metadata"]["namespace"] == sub["metadata"]["namespace"]), None)
        ext = next((e for e in (dest or {}).get("spec", {}).get("externalClusters", []) if e["name"] == sub["spec"].get("externalClusterName")), None)
        host = ((ext or {}).get("connectionParameters") or {}).get("host", "")
        logical.append({"from": host.split(".")[0].removesuffix("-rw"), "to": sub["spec"]["cluster"]["name"], "name": sub["spec"].get("name", ""),
                        "applied": bool(sub.get("status", {}).get("applied"))})
    state = {"connected": True, "t": time.time(), "nodes": nodes, "pods": pods, "pvcs": pvcs, "clusters": clusters, "backups": backups,
             "scheduled": sorted(names["sched"]), "poolers": poolers, "servers": servers, "ops": ops,
             "catalog": sorted(names["catalogs"]), "stores": store_chips(stores_j),
             "writer": writer.view(WRITER, time.monotonic()),
             "events": kube_stats.event_rows(events_j, kube_stats.started_at(deploys_j, "cnpg-system", "cnpg-controller-manager")),
             "leftovers": bool(servers) or bool(names["secrets"] & {"klio-server-tls", "klio-dr-tls", "klio-server-ca"}), "dbext": {k: sorted(v) for k, v in dbext.items()}, "logical": logical, "app": app_target(deploys_j), "storage": dict(STORAGE), "_names": names,
             "ports": {"pg": int(ENV["PG_HOST_PORT"]), "ui": PORT, "rustfs": RUSTFS_PORT},
             "logins": {"s3": [ENV.get("S3_USER", ""), ENV.get("S3_PASSWORD", "")], "app": ["app", content.PG_APP_PASSWORD], "superuser": ["postgres", content.PG_SUPERUSER_PASSWORD]}}
    state["done"] = content.evaluate_done(state)
    state["blocked"] = content.evaluate_blocked(state)
    return state


SLOW_STATE_SECS = 2.0
WRITER = {}       # the last counter line of the writer pod: {"pod", "line", "since"}; the poller fills it, build_state only reads it


FORWARDS = {   # the only port-forwards the page may ask for: a fixed command each, nothing from the request goes into it
    "rustfs": lambda port: ["kubectl", "port-forward", "-n", "default", "svc/rustfs", f"{port}:9001", "--address", "127.0.0.1"],
}
FORWARD_PROCS = {}


def port_in_use(port):
    """True if something already accepts connections on localhost:port, on IPv4 or IPv6 (a Docker container or another demo, for instance).
    kubectl can still bind 127.0.0.1 next to a wildcard listener, and then the browser reaches the other process instead of the forward."""
    for fam, addr in ((socket.AF_INET, "127.0.0.1"), (socket.AF_INET6, "::1")):
        try:
            with socket.socket(fam, socket.SOCK_STREAM) as s:
                s.settimeout(0.5)
                if s.connect_ex((addr, port)) == 0:
                    return True
        except OSError:
            pass
    return False


def forward(name):
    """Start (or find) the port-forward `name` and say where it listens: ({"url"}, None) or (None, why not). Bound to 127.0.0.1 only."""
    if name not in FORWARDS:
        return None, "unknown forward"
    p = FORWARD_PROCS.get(name)
    if not p or p.poll() is not None:
        if port_in_use(RUSTFS_PORT):
            return None, f"port {RUSTFS_PORT} on localhost is already in use by another process (another demo or a container?). Stop it, or set RUSTFS_CONSOLE_PORT to a free port"
        p = subprocess.Popen(FORWARDS[name](RUSTFS_PORT), env=ENV, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=DEMO)
        FORWARD_PROCS[name] = p
        time.sleep(1.5)                      # a busy port or a missing service ends the process at once
        if p.poll() is not None:
            return None, ((p.stdout.read() or "").strip().splitlines() or ["the port-forward ended at once"])[-1][:200]
    return {"url": f"https://localhost:{RUSTFS_PORT}/rustfs/console/"}, None   # RustFS serves TLS (cert-manager's own CA): the browser warns once


def stop_forwards():
    for p in FORWARD_PROCS.values():
        if p.poll() is None:
            p.terminate()


def read_writer(pod):
    """The writer's last log line (step 2.5 ends every line with its counters). Runs in the pool, never in the request path."""
    lines = (PROXY.get_text(f"/api/v1/namespaces/{NS_DEMO}/pods/{pod}/log?container=writer&tailLines=1") or "").strip().splitlines()
    if not lines:
        set_writer({})
        return
    prev = WRITER if WRITER.get("pod") == pod else None
    set_writer({**writer.advance(prev, lines[-1], time.monotonic()), "pod": pod})


def set_writer(sample):
    """The one place that rebinds WRITER: readers see the old dict or the new one, never a half-built one."""
    global WRITER
    WRITER = sample


def writer_pod(st):
    """The newest ready, non-deleting app-writer pod of a snapshot, or None."""
    pods = [p for p in st.get("pods", []) if p["kind"] == "app" and p["ready"] and not p["deleting"]]
    return max(pods, key=lambda p: p.get("created") or "")["name"] if pods else None


def publish(st):
    """Replace the snapshot without a moment where it is empty (readers hold no lock): add the new keys, then drop the old ones.
    A snapshot older than the one already published is ignored: two slow rebuilds (the poller and a ?fresh=1 request) can finish in reverse order."""
    if st.get("t", 0) < STATE.get("t", 0):
        return
    STATE.update(st)
    for k in [k for k in STATE if k not in st]:
        STATE.pop(k, None)


def refresh_state():
    """Rebuild the snapshot now and publish it. Used by the poller, and by /api/state?fresh=1 (the page asks for it when a step ends)."""
    t0 = time.time()
    st = build_state()
    took = time.time() - t0
    if took > SLOW_STATE_SECS:
        log(f"build_state took {took:.1f}s (over {SLOW_STATE_SECS:.0f}s: the page will show old data)")
    publish(st)
    return st


def poller():
    last_probe = last_store = last_writer = 0
    last_error = None
    while True:
        try:
            st = refresh_state()
            if last_error:
                log("state polling recovered")
                last_error = None
            now = time.time()
            if now - last_probe > 2.5:
                last_probe = now
                for c in st["clusters"]:
                    if c["primary"] and not c["hibernated"]:
                        pod = next((p for p in st["pods"] if p["name"] == c["primary"] and p["ready"] and not p["deleting"]), None)
                        if pod:
                            pool.submit(probe, c["ns"], c["name"], c["primary"])
            if now - last_writer > 2:
                last_writer = now
                wp = writer_pod(st)
                if wp:
                    pool.submit(read_writer, wp)
                else:
                    set_writer({})
            if now - last_store > 6:
                last_store = now
                pool.submit(probe_storage, st)
        except Exception as e:  # noqa: BLE001
            msg = f"{type(e).__name__}: {str(e)[:160]}"
            if msg != last_error:
                log("state polling failed: " + msg)
                last_error = msg
            publish({"connected": False, "t": time.time(), "error": str(e)[:200], "nodes": [], "pods": [], "clusters": [], "backups": [], "done": {}})
            PROXY.stop()
        wake.wait(1.5)
        wake.clear()


def public_state():
    return {k: v for k, v in STATE.items() if not k.startswith("_")}


# ═══════════════════════════ running commands ═══════════════════════════
# `kubectl cnpg psql` runs `kubectl exec -it`; with a heredoc on stdin it prints this harmless warning on every call
NOISE = "Unable to use a TTY - input is not a terminal or the right kind of file\n"
JOBS = {}
JOB_SEQ = [0]
JOB_LOCK = threading.Lock()
MAX_OUT = 3_000_000


class Job:
    def __init__(self, cmd, step=""):
        with JOB_LOCK:
            JOB_SEQ[0] += 1
            self.id = JOB_SEQ[0]
        self.cmd, self.step, self.out, self.done, self.rc, self.t0, self.t1 = cmd, step, "", False, None, time.time(), None
        self.proc = None
        JOBS[self.id] = self
        for old in [k for k in JOBS if k < self.id - 40]:
            JOBS.pop(old, None)
        threading.Thread(target=self.run, daemon=True).start()

    def run(self):
        dec = codecs.getincrementaldecoder("utf-8")("replace")
        try:
            self.proc = subprocess.Popen(["bash", "-c", self.cmd], cwd=DEMO, env=ENV, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                         stderr=subprocess.STDOUT, start_new_session=True)
            wake.set()
            while True:
                chunk = os.read(self.proc.stdout.fileno(), 4096)
                if not chunk:
                    break
                if len(self.out) < MAX_OUT:
                    self.out += dec.decode(chunk).replace(NOISE, "")
            self.proc.wait()
            self.rc = self.proc.returncode
        except Exception as e:  # noqa: BLE001
            self.out += f"\n[server error] {e}\n"
            self.rc = 1
        self.done, self.t1 = True, time.time()
        time.sleep(0.3)
        wake.set()

    def cancel(self):
        if self.proc and not self.done:
            try:
                os.killpg(self.proc.pid, signal.SIGTERM)
            except Exception:  # noqa: BLE001
                pass


# ═══════════════════════════ SQL console ═══════════════════════════
def console_targets():
    out = []
    for c in STATE.get("clusters", []):
        pods = sorted([p for p in STATE.get("pods", []) if p["kind"] == "pg" and p["cluster"] == c["name"] and p["ns"] == c["ns"] and p["ready"] and not p["deleting"]], key=lambda p: p["name"])
        out.append({"ns": c["ns"], "cluster": c["name"], "primary": c["primary"],
                    "pods": [{"name": p["name"], "role": p["role"]} for p in pods]})
    return out


def run_psql(body):
    ns, pod, db, sql = body.get("ns", ""), body.get("pod", ""), body.get("db", "app"), body.get("sql", "")
    if not (re.fullmatch(r"[a-z0-9-]+", ns) and re.fullmatch(r"[a-z0-9-]+", pod) and re.fullmatch(r"[A-Za-z0-9_-]+", db)):
        return {"ok": False, "out": "bad target"}
    t0 = time.time()
    args = ["kubectl", "-n", ns, "exec", "-i", pod, "-c", "postgres", "--", "psql", "-X", "-U", "postgres", "-d", db, "-P", "pager=off", "-P", "null=∅"]
    try:
        p = subprocess.run(args, env=ENV, input=sql, capture_output=True, text=True, timeout=180)
        out = (p.stdout or "") + (("\n" + p.stderr) if p.stderr else "")
        return {"ok": p.returncode == 0, "out": out.strip() or "(no output)", "ms": int((time.time() - t0) * 1000)}
    except subprocess.TimeoutExpired:
        return {"ok": False, "out": "timed out after 180 s", "ms": 180000}


# ═══════════════════════════ Shell console (real pty) ═══════════════════════════
def user_shell():
    """The shell of the person running the demo: $SHELL, else the login shell of their account, else /bin/sh."""
    cands = [os.environ.get("SHELL")]
    try:
        cands.append(pwd.getpwuid(os.getuid()).pw_shell)
    except KeyError:
        pass
    return next((c for c in cands if c and os.path.isabs(c) and os.access(c, os.X_OK)), "/bin/sh")


def shell_launch(shell, workdir):
    """(argv, extra environment) that start `shell` the way a new terminal window would (login, interactive, so the person's own prompt, aliases and
    PATH are there), and then put the demo's KUBECONFIG back: a `export KUBECONFIG=...` in their startup files must not point this console at another
    cluster. Bash and zsh get a throw-away startup file in `workdir` for that; fish takes it as an init command; other shells start as they are."""
    name, kc = os.path.basename(shell).lstrip("-"), shlex.quote(KUBECONFIG)
    if name == "bash":
        rc = os.path.join(workdir, "bashrc")
        with open(rc, "w") as f:   # what a login bash reads, in its own order, and then ours
            f.write('for f in "$HOME/.bash_profile" "$HOME/.bash_login" "$HOME/.profile"; do [ -f "$f" ] && { . "$f"; break; }; done\n'
                    f'export KUBECONFIG={kc}\nPS1="cnpg $PS1"\n')
        return [shell, "--rcfile", rc, "-i"], {}
    if name == "zsh":
        orig = os.environ.get("ZDOTDIR") or os.path.expanduser("~")
        with open(os.path.join(workdir, ".zshenv"), "w") as f:   # hand zsh back to the person's own files at once; ours only runs before the first prompt
            f.write(f'ZDOTDIR={shlex.quote(orig)}\n[ -f "$ZDOTDIR/.zshenv" ] && . "$ZDOTDIR/.zshenv"\n'
                    f'_cnpg_once() {{ export KUBECONFIG={kc}; PROMPT="cnpg $PROMPT"; add-zsh-hook -d precmd _cnpg_once; }}\n'
                    'autoload -Uz add-zsh-hook && add-zsh-hook precmd _cnpg_once\n')
        return [shell, "-l", "-i"], {"ZDOTDIR": workdir}
    if name == "fish":
        return [shell, "-l", "-i", "-C", f"set -gx KUBECONFIG {kc}"], {}
    return [shell, "-l", "-i"], {}


TERMS, TERM_LOCK, TERM_SEQ = {}, threading.Lock(), [0]
TERM_MAX = 2_000_000


class Term:
    """An interactive session of the user's own shell on a pty. Output is kept in a buffer; the browser long-polls it by offset."""

    def __init__(self, cols, rows):
        with TERM_LOCK:
            TERM_SEQ[0] += 1
            self.id = TERM_SEQ[0]
            TERMS[self.id] = self
        env = {k: v for k, v in ENV.items() if k != "NO_COLOR"}
        env.update(TERM="xterm-256color", COLORTERM="truecolor")
        self.shell = user_shell()
        self.workdir = tempfile.mkdtemp(prefix="cnpg-shell-")
        argv, more = shell_launch(self.shell, self.workdir)
        env.update(more)
        self.buf, self.base, self.done, self.rc = bytearray(), 0, False, None
        self.cv = threading.Condition()
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            try:
                os.chdir(DEMO)
                os.execvpe(argv[0], argv, env)
            finally:
                os._exit(127)
        self.resize(cols, rows)
        threading.Thread(target=self.pump, daemon=True).start()

    def resize(self, cols, rows):
        try:
            fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", max(2, rows), max(2, cols), 0, 0))
        except OSError:
            pass

    def pump(self):
        while True:
            try:
                data = os.read(self.fd, 65536)
            except OSError:
                data = b""
            if not data:
                break
            with self.cv:
                self.buf += data
                if len(self.buf) > TERM_MAX:
                    cut = len(self.buf) - TERM_MAX // 2
                    del self.buf[:cut]
                    self.base += cut
                self.cv.notify_all()
        try:
            _, st = os.waitpid(self.pid, 0)
            self.rc = os.waitstatus_to_exitcode(st)
        except Exception:  # noqa: BLE001
            self.rc = 0
        shutil.rmtree(self.workdir, ignore_errors=True)
        with self.cv:
            self.done = True
            self.cv.notify_all()

    def write(self, data):
        if not self.done:
            try:
                os.write(self.fd, data)
            except OSError:
                pass

    def read(self, off, wait=20.0):
        with self.cv:
            if off < self.base + len(self.buf) or self.done:
                pass
            else:
                self.cv.wait(wait)
            off = max(off, self.base)
            chunk = bytes(self.buf[off - self.base:])
            return {"data": base64.b64encode(chunk).decode(), "next": off + len(chunk), "done": self.done, "rc": self.rc}

    def close(self):
        if not self.done:
            try:
                os.killpg(self.pid, signal.SIGHUP)
            except Exception:  # noqa: BLE001
                try:
                    os.kill(self.pid, signal.SIGHUP)
                except Exception:  # noqa: BLE001
                    pass
        TERMS.pop(self.id, None)
        try:
            os.close(self.fd)
        except OSError:
            pass


# ═══════════════════════════ HTTP ═══════════════════════════
class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _ok_host(self):
        # a local server that runs shell commands: refuse DNS-rebinding and cross-site requests
        host = (self.headers.get("Host") or "").split(":")[0]
        if host not in ("localhost", "127.0.0.1", "[::1]"):
            return False
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).hostname not in ("localhost", "127.0.0.1", "::1"):
            return False
        return True

    def _send(self, code, body, ctype="application/json"):
        b = body if isinstance(body, bytes) else (body if isinstance(body, str) else json.dumps(body)).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        if not self._ok_host():
            return self._send(403, {"error": "forbidden"})
        u = urlparse(self.path)
        q = parse_qs(u.query)
        if u.path == "/api/content":
            return self._send(200, content.render())
        if u.path == "/api/state":
            if q.get("fresh"):                  # rebuild on the spot instead of waiting for the poller; fall back to the last snapshot
                try:
                    refresh_state()
                except Exception as e:  # noqa: BLE001
                    log(f"fresh state failed: {type(e).__name__}: {str(e)[:160]}")
            return self._send(200, public_state())
        if u.path == "/api/console":
            return self._send(200, console_targets())
        if u.path == "/api/term/read":
            t = TERMS.get(int(q.get("id", ["0"])[0]))
            if not t:
                return self._send(404, {"error": "unknown terminal"})
            return self._send(200, t.read(int(q.get("from", ["0"])[0])))
        if u.path == "/api/job":
            j = JOBS.get(int(q.get("id", ["0"])[0]))
            if not j:
                return self._send(404, {"error": "unknown job"})
            off = int(q.get("from", ["0"])[0])
            return self._send(200, {"text": j.out[off:], "next": len(j.out), "done": j.done, "rc": j.rc,
                                    "secs": round((j.t1 or time.time()) - j.t0, 1)})
        path = "/index.html" if u.path in ("/", "") else u.path
        fp = os.path.normpath(os.path.join(STATIC, path.lstrip("/")))
        if not fp.startswith(STATIC) or not os.path.isfile(fp):
            return self._send(404, {"error": "not found"})
        ctype = mimetypes.guess_type(fp)[0] or "application/octet-stream"
        with open(fp, "rb") as f:
            return self._send(200, f.read(), ctype + ("; charset=utf-8" if ctype.startswith("text/") or ctype.endswith("javascript") else ""))

    def do_POST(self):
        if not self._ok_host() or self.headers.get("X-Demo") != "1":
            return self._send(403, {"error": "forbidden"})
        ln = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(ln) or b"{}")
        u = urlparse(self.path)
        if u.path == "/api/run":
            cmd = body.get("cmd", "")
            if not cmd.strip():
                return self._send(400, {"error": "empty command"})
            return self._send(200, {"id": Job(cmd, body.get("step", "")).id})
        if u.path == "/api/forward":
            r, why = forward(str(body.get("name", "")))
            return self._send(200, r) if r else self._send(400, {"error": why})
        if u.path == "/api/reset":
            return self._send(200, {"id": Job("bash app/reset.sh", "reset").id})
        if u.path == "/api/cancel":
            j = JOBS.get(int(body.get("id", 0)))
            if j:
                j.cancel()
            return self._send(200, {})
        if u.path == "/api/term/open":
            t = Term(int(body.get("cols", 80)), int(body.get("rows", 24)))
            return self._send(200, {"id": t.id, "shell": os.path.basename(t.shell)})
        if u.path.startswith("/api/term/"):
            t = TERMS.get(int(body.get("id", 0)))
            if not t:
                return self._send(404, {"error": "unknown terminal"})
            op = u.path.rsplit("/", 1)[1]
            if op == "input":
                t.write(base64.b64decode(body.get("data", "")))
            elif op == "resize":
                t.resize(int(body.get("cols", 80)), int(body.get("rows", 24)))
            elif op == "close":
                t.close()
            return self._send(200, {})
        if u.path == "/api/psql":
            return self._send(200, run_psql(body))
        self._send(404, {"error": "not found"})


def main():
    threading.Thread(target=poller, daemon=True).start()
    print(f"CloudNativePG Studio on http://localhost:{PORT}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()


if __name__ == "__main__":
    try:
        main()
    finally:
        for _t in list(TERMS.values()):
            _t.close()
        PROXY.stop()
        stop_forwards()
