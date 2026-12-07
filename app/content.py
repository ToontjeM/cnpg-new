"""Tutorial content: tabs, narrative and the command of every step.

The command shown in the browser is exactly what runs (bash, in the repository folder, with the demo's own
kubeconfig whose default namespace is `demo`). `done` predicates look at the live state, never at stored progress.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))


def _config():
    """Versions come from config.env (the single source of truth), overridable from the environment."""
    cfg = {}
    try:
        for line in open(os.path.join(os.path.dirname(HERE), "config.env")):
            m = re.match(r'^([A-Z_]+)="\$\{\1:-(.*?)\}"', line.strip())
            if m:
                cfg[m.group(1)] = os.environ.get(m.group(1), m.group(2))
    except OSError:
        pass
    return cfg


CFG = _config()
CNPG = CFG.get("CNPG_VERSION", "1.30.1")
BARMAN = CFG.get("BARMAN_PLUGIN_VERSION", "v0.15.1")
KLIO = CFG.get("KLIO_VERSION", "0.0.20")
def _pg(name):
    """A PostgreSQL version from config.env. No default here: config.env is the one place that owns them (check.py enforces it)."""
    if name not in CFG:
        raise SystemExit(f"config.env has no {name}=\"${{{name}:-...}}\" line (the PostgreSQL versions live there)")
    return CFG[name]


PGIMG = CFG.get("PG_REPO", "ghcr.io/cloudnative-pg/postgresql")
PG_FROM_MAJOR = _pg("PG_FROM_MAJOR")
PG_FROM_TAG = _pg("PG_FROM_TAG")        # the demo starts here
PG_MINOR_TAG = _pg("PG_MINOR_TAG")      # step 7.1: minor update of the starting major
PG_TO_MAJOR = _pg("PG_TO_MAJOR")          # step 7.3: major upgrade target
PG_TO_TAG = _pg("PG_TO_TAG")
PG_KLIO_MAJOR = _pg("PG_KLIO_MAJOR")          # the Klio tab stays on its own major
PG_KLIO_TAG = _pg("PG_KLIO_TAG")
EXT_SUFFIX = _pg("EXT_SUFFIX")
EXT_REGISTRY = _pg("EXT_REGISTRY")
POSTGIS_VERSION = _pg("POSTGIS_VERSION")
TIMESCALEDB_VERSION = _pg("TIMESCALEDB_VERSION")
POSTGIS_IMAGE = f"{EXT_REGISTRY}/postgis-extension:{POSTGIS_VERSION}-{EXT_SUFFIX}"
TIMESCALEDB_IMAGE = f"{EXT_REGISTRY}/timescaledb-oss:{TIMESCALEDB_VERSION}-{EXT_SUFFIX}"
PG_APP_PASSWORD = _pg("PG_APP_PASSWORD")              # the logins of pg-main: config.env owns them, step 2.1 and the Intro page take them from here
PG_SUPERUSER_PASSWORD = _pg("PG_SUPERUSER_PASSWORD")
# Step text writes versions as @PG_..@ tokens; all_tabs() fills them from config.env, the one place that owns them.
TOKENS = {"@PG_REPO@": PGIMG, "@PG_FROM_MAJOR@": PG_FROM_MAJOR, "@PG_FROM_TAG@": PG_FROM_TAG, "@PG_MINOR_TAG@": PG_MINOR_TAG,
          "@PG_TO_MAJOR@": PG_TO_MAJOR, "@PG_TO_TAG@": PG_TO_TAG, "@PG_KLIO_MAJOR@": PG_KLIO_MAJOR, "@PG_KLIO_TAG@": PG_KLIO_TAG,
          "@POSTGIS_VERSION@": POSTGIS_VERSION, "@POSTGIS_IMAGE@": POSTGIS_IMAGE,
          "@TIMESCALEDB_VERSION@": TIMESCALEDB_VERSION, "@TIMESCALEDB_IMAGE@": TIMESCALEDB_IMAGE,
          "@PG_APP_PASSWORD@": PG_APP_PASSWORD, "@PG_SUPERUSER_PASSWORD@": PG_SUPERUSER_PASSWORD}
DOCS = "https://cloudnative-pg.io/documentation/current"


# ───────────────────────────── helpers for `done` ─────────────────────────────
def cl(s, name):
    return next((c for c in s.get("clusters", []) if c["name"] == name), None)


def healthy(name, instances=None):
    def f(s):
        c = cl(s, name)
        return bool(c and c["phase"].startswith("Cluster in healthy state") and c["ready"] == c["instances"]
                    and (instances is None or c["instances"] == instances))
    return f


def has(kind, name):
    return lambda s: name in s.get("_names", {}).get(kind, set())


def backup_done(cluster, method=None):
    return lambda s: any(b["cluster"] == cluster and b["phase"] == "completed" and (method is None or b["method"].startswith(method))
                         for b in s.get("backups", []))


def major(name, n):
    return lambda s: bool(cl(s, name) and cl(s, name)["ver"].startswith(f"{n}.") and healthy(name)(s))


# ───────────────────────────── dependencies between steps ─────────────────────────────
# A step can only run when everything it needs exists in the live cluster. Each requirement has a predicate over the
# live state, the message shown when it is unmet, and the step that satisfies it (the UI links to it).
def _ops(k):
    return lambda s: bool(s.get("ops", {}).get(k))


def _cluster_exists(name):
    return lambda s: cl(s, name) is not None


def _not_healthy(s, name, step):
    """Missing and busy are different problems: the first needs a step, the second only a little patience."""
    c = cl(s, name)
    if not c:
        return f"the cluster <code>{name}</code> has not been deployed yet", step
    return f"<code>{name}</code> is still busy: {c['phase'].lower()} ({c['ready']} of {c['instances']} instances ready). It unblocks when it is healthy again", None


REQS = {
    "cnpg":      (_ops("cnpg"), "the CloudNativePG operator is not installed", "1.3"),
    "certmgr":   (_ops("certmanager"), "cert-manager is not running", "1.1"),
    "barman":    (_ops("barman"), "the Barman Cloud plugin is not installed", "1.5"),
    "catalog":   (has("catalogs", "postgresql"), "the image catalog <code>postgresql</code> does not exist", "1.6"),
    "store":     (has("stores", "barman-store"), "the ObjectStore <code>barman-store</code> does not exist", "1.7"),
    "main":      (healthy("pg-main"), lambda s: _not_healthy(s, "pg-main", "2.1"), None),
    "main4":     (lambda s: bool(cl(s, "pg-main") and cl(s, "pg-main")["instances"] >= 4),
                  lambda s: ("<code>pg-main</code> already has just %d instances: scale out first, then back down" % cl(s, "pg-main")["instances"]
                             if cl(s, "pg-main") else "the cluster <code>pg-main</code> has not been deployed yet", "2.6"), "2.6"),
    "data":      (lambda s: bool(cl(s, "pg-main") and (cl(s, "pg-main")["rows"] or 0) > 1000),
                  "the <code>events</code> table holds no data yet: the upgrade is meant to show that data survives it", "2.4"),
    "main19":    (healthy("pg-main-19"), lambda s: _not_healthy(s, "pg-main-19", "7.3"), None),
    "repl":      (lambda s: any(x["to"] == "pg-main-19" and x["applied"] for x in s.get("logical", [])), "the logical replication to <code>pg-main-19</code> is not running", "7.4"),
    "cut":       (lambda s: (s.get("app") or {}).get("host") == "pg-main-19-rw", "the application does not run on <code>pg-main-19</code> yet", "7.5"),
    "app":       (has("deployments", "app-writer"), "the <code>app-writer</code> application is not running", "2.5"),
    "ext_gis":   (lambda s: "postgis" in (cl(s, "pg-main") or {}).get("ext", []), "<code>pg-main</code> has no PostGIS extension image yet", "3.2"),
    "ext_ts":    (lambda s: "timescaledb-oss" in (cl(s, "pg-main") or {}).get("ext", []), "<code>pg-main</code> has no TimescaleDB extension image yet", "3.5"),
    "bkp_main":  (backup_done("pg-main", "barman"), "there is no completed backup of <code>pg-main</code> yet", "4.2"),
    "restore":   (_cluster_exists("pg-restore"), "there is no <code>pg-restore</code> cluster to remove", "5.1"),
    "pitr":      (_cluster_exists("pg-pitr"), "there is no <code>pg-pitr</code> cluster to remove", "5.5"),
    "fenced":    (lambda s: bool(cl(s, "pg-main") and cl(s, "pg-main")["fenced"]), "no instance is fenced", "6.5"),
    "hibernated": (lambda s: bool(cl(s, "pg-main") and cl(s, "pg-main")["hibernated"]), "<code>pg-main</code> is not hibernated", "6.9"),
    "klio_key":  (lambda s: {"klio-encryption-key-age", "klio-age-identity"} <= s.get("_names", {}).get("klio_secrets", set()),
                  "the Klio encryption key does not exist. It is made with the encryption tool <code>age</code>, which was not installed when this platform was set up. Install it (<code>brew install age</code>) and set the platform up again", None),
    "klio_op":   (_ops("klio"), "the Klio operator is not installed", "8.1"),
    "klio_cert": (lambda s: {"klio-server-tls", "pg-klio-klio-user"} <= s.get("_names", {}).get("certs_ready", set()), "the Klio certificates are not issued", "8.2"),
    "klio_sec":  (has("secrets", "klio-server-tls"), "the Klio certificates were not copied into the <code>demo</code> namespace", "8.3"),
    "klio_srv":  (lambda s: any(p["kind"] == "klio" and p["name"].startswith("klio-server") and p["ready"] for p in s.get("pods", [])),
                  "the Klio server is not running", "8.4"),
    "klio_dbs":  (lambda s: healthy("pg-klio")(s) and healthy("pg-barman")(s), "<code>pg-klio</code> and <code>pg-barman</code> are not both healthy", "8.5"),
    "klio_data": (lambda s: all(cl(s, n) and (cl(s, n)["rows"] or 0) >= 300000 for n in ("pg-klio", "pg-barman")),
                  "the comparison clusters do not hold their data yet", "8.6"),
    "klio_pitr": (_cluster_exists("pg-klio-pitr"), "there is no <code>pg-klio-pitr</code> cluster to remove", "8.10"),
    "klio_rows": (lambda s: all(cl(s, n) and (cl(s, n)["rows"] or 0) >= 300000 for n in ("pg-klio", "pg-barman")),
                  "the comparison clusters hold no data (the OOPS in 8.10 deleted it)", "8.11"),
    "klio_bkp":  (lambda s: backup_done("pg-klio", "klio")(s) and backup_done("pg-barman", "barman")(s), "the first backups of both clusters do not exist yet", "8.8"),
}

NEEDS = {
    "1.4": ["cnpg"], "1.5": ["cnpg", "certmgr"], "1.6": ["cnpg"],
    "1.7": ["cnpg", "barman"], "2.1": ["cnpg", "barman", "catalog", "store"],
    "2.2": ["main"], "2.3": ["main"], "2.4": ["main"], "2.5": ["main"], "2.6": ["main"], "2.7": ["main4"], "2.8": ["main", "app"], "2.9": ["main"],
    "3.1": ["main"], "3.2": ["main"], "3.3": ["main", "ext_gis"], "3.4": ["main", "ext_gis"], "3.5": ["main"], "3.6": ["main", "ext_ts"],
    "4.1": ["main", "store"], "4.2": ["main", "barman", "store"], "4.3": ["bkp_main"], "4.4": ["main", "barman", "store"], "4.5": ["bkp_main"],
    "5.1": ["main", "bkp_main"], "5.2": ["restore"], "5.3": ["main"], "5.4": ["main"], "5.5": ["main", "bkp_main"], "5.6": ["pitr"],
    "6.1": ["app"], "6.2": ["main"], "6.3": ["main"], "6.4": ["main"], "6.5": ["main"], "6.6": ["fenced"], "6.7": ["main"], "6.8": ["fenced"], "6.9": ["main"], "6.10": ["hibernated"],
    "7.1": ["main", "catalog"], "7.2": ["main"], "7.3": ["main", "catalog", "barman", "store", "data"], "7.4": ["main", "main19"], "7.5": ["main19", "repl", "app"], "7.6": ["main19", "cut"],
    "7.7": ["main19"], "7.8": ["cnpg"],
    "8.1": ["cnpg", "klio_key"], "8.2": ["klio_op", "certmgr"], "8.3": ["klio_cert"], "8.4": ["klio_sec"], "8.5": ["klio_srv", "barman", "store", "catalog"],
    "8.6": ["klio_dbs"], "8.7": ["klio_dbs"], "8.8": ["klio_dbs"], "8.9": ["klio_bkp"], "8.10": ["klio_bkp"], "8.11": ["klio_pitr"], "8.12": ["klio_bkp", "klio_rows"],
    "8.13": ["klio_srv"], "8.14": ["klio_op", "klio_cert"],
}


def _scale_rule(s):
    """2.2 is how you watch the cluster come up, so it may run at any time while the cluster exists (even while 2.1 is still busy).
    2.6 and 2.7 change the very state the generic rule looks at, and the Live cluster panel already shows their progress,
    so they only need the cluster to exist: no warning while it is scaling, none once it has scaled."""
    if cl(s, "pg-main"):
        return []
    return [{"msg": "the cluster <code>pg-main</code> has not been deployed yet", "step": "2.1"}]


STEP_RULES = {"2.2": _scale_rule, "2.6": _scale_rule, "2.7": _scale_rule}


def evaluate_blocked(state):
    """{step id: [{"msg", "step"}]} for every step whose requirements are not met in the live state."""
    ok = {}
    for k, (fn, _, _) in REQS.items():
        try:
            ok[k] = bool(fn(state))
        except Exception:  # noqa: BLE001
            ok[k] = False
    def why(k):
        _, msg, step = REQS[k]
        msg, step = msg(state) if callable(msg) else (msg, step)
        return {"msg": msg, "step": step}

    out = {sid: [why(k) for k in keys if not ok[k]]
           for sid, keys in NEEDS.items() if sid not in STEP_RULES and not all(ok[k] for k in keys)}
    for sid, rule in STEP_RULES.items():
        try:
            why_not = rule(state)
        except Exception:  # noqa: BLE001
            why_not = []
        if why_not:
            out[sid] = why_not
    return out


# ───────────────────────────── shared snippets ─────────────────────────────
PSQL_MAIN = 'kubectl cnpg psql pg-main -- -d app'

STORE_YAML = """apiVersion: barmancloud.cnpg.io/v1
kind: ObjectStore
metadata: { name: barman-store }
spec:
  retentionPolicy: "30d"
  configuration:
    destinationPath: s3://barman-bucket/
    endpointURL: https://rustfs.default.svc:9000          # S3 inside the kind cluster, with TLS
    endpointCA: { name: rustfs-tls, key: tls.crt }
    s3Credentials:
      accessKeyId:     { name: rustfs-secret, key: RUSTFS_ACCESS_KEY }
      secretAccessKey: { name: rustfs-secret, key: RUSTFS_SECRET_KEY }
    wal:  { compression: gzip }
    data: { compression: gzip }"""


SETTLE = """until [ "$(kubectl get cluster pg-main -o jsonpath='{.status.readyInstances}')" = "$(kubectl get cluster pg-main -o jsonpath='{.spec.instances}')" ] \\
  && [ "$(kubectl get pods -l cnpg.io/cluster=pg-main,cnpg.io/podRole=instance --no-headers | wc -l | tr -d ' ')" = "$(kubectl get cluster pg-main -o jsonpath='{.spec.instances}')" ] \\
  && [ -z "$(kubectl get pods -l cnpg.io/cluster=pg-main,cnpg.io/jobRole --no-headers 2>/dev/null)" ]; do sleep 2; done"""   # wait for the operator to converge: no join job, no terminating pod


def tabs():
    return [
        # ═══════════════════════════ 1 · PLATFORM ═══════════════════════════
        {
            "id": "platform", "nav": "Platform", "icon": "platform",
            "deploy": ["1.2", "1.3", "1.5", "1.6", "1.7"],   # the steps the "Deploy the full platform" button runs, in this order
            "eyebrow": "Step 1 · The operator",
            "title": "Platform: teach Kubernetes about Postgres",
            "lede": "Kubernetes knows pods and volumes, not databases. The CloudNativePG operator adds a new kind of object, "
                    "the <code>Cluster</code>, and a controller that keeps it true: replicas, failover, backups, upgrades.",
            "concepts": [
                {"h": "Operator", "p": "A controller that watches <code>Cluster</code> objects and makes reality match. It "
                    "talks to Postgres directly, not through StatefulSets, so it can make database-aware decisions."},
                {"h": "Plugins", "p": "Backup and recovery are plugins that run as a sidecar next to Postgres. "
                    "The <b>Barman Cloud</b> plugin ships WAL and base backups to S3. <b>Klio</b> is the next generation."},
                {"h": "Image catalog", "p": "A cluster asks for a Postgres <i>major</i> version. The catalog says which image that "
                    "means today. Change one object and every cluster follows: that is how minor updates roll out."},
            ],
            "docs": [("Installation", f"{DOCS}/installation_upgrade/"), ("Image catalogs", f"{DOCS}/image_catalog/")],
            "steps": [
                {"id": "1.1", "title": "What are we running on?", "what": "kubectl get nodes, kubectl get pods -A", "done": lambda s: bool(s.get("nodes")),
                 "why": "A local <b>kind</b> cluster: three nodes for PostgreSQL, one tainted node reserved for Klio, and a control plane. "
                        "S3 object storage (RustFS) and cert-manager are already there. The operator is not: you install it next.",
                 "cmd": "kubectl get nodes -L workload,topology.kubernetes.io/zone\n\nkubectl get pods -A | grep -vE 'kube-system|local-path'",
                 "note": "Watch the <b>Live cluster</b> panel on the right: it follows everything you do, from now on."},
                {"id": "1.2", "title": "The kubectl plugin", "what": "kubectl cnpg version, installs the plugin if it is missing",
                 "why": "<code>kubectl cnpg</code> adds database-aware commands: status, promote, backup, psql, fencing, hibernation. "
                        "It installs as a single binary.",
                 "cmd": "kubectl cnpg version || curl -sSfL \\\n  https://github.com/cloudnative-pg/cloudnative-pg/raw/main/hack/install-cnpg-plugin.sh \\\n  | sh -s -- -b \"$HOME/.local/bin\"",
                 "note": "The first command prints the plugin version if it is installed. If it is not, the second one installs it."},
                {"id": "1.3", "title": "Install the CloudNativePG operator", "what": "kubectl apply --server-side of the operator manifest", "done": lambda s: s["ops"]["cnpg"],
                 "why": "One manifest: the CRDs, the RBAC and the controller Deployment. <code>--server-side</code> because the CRDs are large.",
                 "cmd": f"kubectl apply --server-side -f \\\n  https://github.com/cloudnative-pg/cloudnative-pg/releases/download/v{CNPG}/cnpg-{CNPG}.yaml\n\n"
                        "kubectl rollout status deployment -n cnpg-system cnpg-controller-manager --timeout=300s"},
                {"id": "1.4", "title": "What did that add?", "what": "kubectl get pods and api-resources of postgresql.cnpg.io",
                 "why": "A controller pod and a handful of new API resources. <code>Cluster</code> is the one you will use most.",
                 "cmd": "kubectl get pods -n cnpg-system\n\nkubectl api-resources --api-group=postgresql.cnpg.io"},
                {"id": "1.5", "title": "Install the Barman Cloud plugin", "what": "kubectl apply of the Barman Cloud plugin manifest", "done": lambda s: s["ops"]["barman"],
                 "why": "Backup and WAL archiving to S3 lives in a plugin, so it can evolve independently of the operator. "
                        "It needs cert-manager for the mutual TLS between operator and plugin.",
                 "cmd": f"kubectl apply -f \\\n  https://github.com/cloudnative-pg/plugin-barman-cloud/releases/download/{BARMAN}/manifest.yaml\n\n"
                        "kubectl rollout status deployment -n cnpg-system barman-cloud --timeout=300s"},
                {"id": "1.6", "title": "Which Postgres images may run?", "what": "ClusterImageCatalog: major version to image", "done": has("catalogs", "postgresql"),
                 "why": "A <code>ClusterImageCatalog</code> maps a major version to an exact image. Clusters will say <code>major: @PG_FROM_MAJOR@</code>, never an image tag. "
                        "The images are already loaded into the nodes, so nothing waits for a download. The @PG_FROM_MAJOR@ entry is what <code>pg-main</code> runs on, @PG_TO_MAJOR@ is where the Upgrades tab takes it, and @PG_KLIO_MAJOR@ is for the Klio tab, which stays on a version it was tested with.",
                 "cmd": f"kubectl apply -f - <<'EOF'\napiVersion: postgresql.cnpg.io/v1\nkind: ClusterImageCatalog\nmetadata:\n  name: postgresql\nspec:\n  images:\n"
                        f"  - major: @PG_FROM_MAJOR@\n    image: {PGIMG}:@PG_FROM_TAG@\n  - major: @PG_TO_MAJOR@\n    image: {PGIMG}:@PG_TO_TAG@\n  - major: @PG_KLIO_MAJOR@\n    image: {PGIMG}:@PG_KLIO_TAG@\nEOF\n\nkubectl get clusterimagecatalog postgresql -o jsonpath='{{range .spec.images[*]}}{{.major}} -> {{.image}}{{\"\\n\"}}{{end}}'",
                 "note": "Note that @PG_FROM_MAJOR@ is on <b>@PG_FROM_TAG@</b>. In the Upgrades tab you move it to @PG_MINOR_TAG@ with one change."},
                {"id": "1.7", "title": "Where do backups and WAL go?", "what": "ObjectStore (barmancloud.cnpg.io): the S3 destination", "done": has("stores", "barman-store"),
                 "why": "An <code>ObjectStore</code> tells the Barman Cloud plugin which bucket to use. The credentials and the CA of the S3 service are "
                        "ordinary Secrets that are already in the <code>demo</code> namespace.",
                 "cmd": f"kubectl apply -f - <<'EOF'\n{STORE_YAML}\nEOF\n\nkubectl get objectstore,secret",
                 "note": "Defining it first means the cluster archives WAL from its very first second."},
            ],
        },
        # ═══════════════════════════ 2 · CLUSTER ═══════════════════════════
        {
            "id": "cluster", "nav": "Cluster", "icon": "relational",
            "eyebrow": "Step 2 · A database",
            "title": "Cluster: three Postgres instances from one manifest",
            "lede": "You describe the database you want. The operator creates the pods, the volumes, the services and the secrets, "
                    "starts a primary, clones two replicas from it and keeps them streaming.",
            "concepts": [
                {"h": "Primary and replicas", "p": "One instance takes writes, the others follow through streaming replication. "
                    "With <code>synchronous: {method: any, number: 1}</code> a commit also waits for any one replica, "
                    "and <code>dataDurability: required</code> pauses writes rather than risk losing one: no lost transactions on failover."},
                {"h": "Services", "p": "Three, created for you. <code>-rw</code> always points at the primary, <code>-ro</code> only at the replicas, "
                    "and <code>-r</code> at any instance, primary included. Applications never need to know which pod is which."},
                {"h": "Declarative", "p": "Scale out, add a pooler, change a parameter: you edit an object and the operator converges. "
                    "No runbooks, no manual cloning."},
            ],
            "docs": [("Quickstart", f"{DOCS}/quickstart/"), ("Replication", f"{DOCS}/replication/"), ("Connection pooling", f"{DOCS}/connection_pooling/")],
            "steps": [
                {"id": "2.1", "title": "Deploy the cluster", "what": "Cluster: 3 instances, quorum sync replication, plugin WAL archiving", "done": healthy("pg-main", 3),
                 "why": "This is the whole database: three instances, Postgres @PG_FROM_MAJOR@ chosen by major version, replication slots for HA, quorum-based synchronous replication (one replica must confirm each commit), "
                        "WAL archiving through the plugin, and a NodePort service so you can reach it from your laptop. "
                        "Watch the <b>Live cluster</b> panel: first a primary, then the replicas join one by one. "
                        "The two Secrets at the top give the demo known logins (<code>app</code> / <code>@PG_APP_PASSWORD@</code> and <code>postgres</code> / <code>@PG_SUPERUSER_PASSWORD@</code>); "
                        "left out, the operator generates a random password for each.",
                 "cmd": """kubectl apply -f - <<'EOF'
apiVersion: v1
kind: Secret
metadata: { name: pg-main-app }
type: kubernetes.io/basic-auth
stringData: { username: app, password: @PG_APP_PASSWORD@ }
---
apiVersion: v1
kind: Secret
metadata: { name: pg-main-superuser }
type: kubernetes.io/basic-auth
stringData: { username: postgres, password: @PG_SUPERUSER_PASSWORD@ }
---
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata: { name: pg-main }
spec:
  instances: 3
  imageCatalogRef: { apiGroup: postgresql.cnpg.io, kind: ClusterImageCatalog, name: postgresql, major: @PG_FROM_MAJOR@ }
  imagePullPolicy: IfNotPresent
  enableSuperuserAccess: true
  superuserSecret: { name: pg-main-superuser }    # known passwords for the demo; left out, the operator generates random ones
  replicationSlots: { highAvailability: { enabled: true } }
  primaryUpdateMethod: switchover        # a rolling update moves the primary to an updated replica; the default restarts it in place
  postgresql:
    parameters:
      pg_stat_statements.max: "10000"
      pg_stat_statements.track: all
      checkpoint_timeout: 30s                    # short, so a base backup does not idle for minutes waiting for a checkpoint
    synchronous: { method: any, number: 1, dataDurability: required }   # quorum: a commit waits for any 1 of the 2 replicas
  bootstrap:
    initdb: { database: app, owner: app, secret: { name: pg-main-app } }
  storage: { size: 1Gi }
  resources:
    requests: { cpu: 100m, memory: 256Mi }
    limits:   { memory: 1Gi }
  affinity:
    nodeSelector: { workload: postgres }
  managed:
    services:
      additional:
      - selectorType: rw
        serviceTemplate:
          metadata: { name: pg-main-rw-np }
          spec:
            type: NodePort
            ports: [{ name: postgres, port: 5432, targetPort: 5432, nodePort: 30432 }]
  plugins:
  - name: barman-cloud.cloudnative-pg.io
    isWALArchiver: true                       # WAL goes to S3 through the plugin sidecar
    parameters: { barmanObjectName: barman-store }
EOF

kubectl wait --for=condition=Ready cluster/pg-main --timeout=420s
"""+SETTLE+"""
kubectl get pods -l cnpg.io/cluster=pg-main -o wide""",
                 "note": "Each pod has two containers: <code>postgres</code> and the <code>plugin-barman-cloud</code> sidecar."},
                {"id": "2.2", "title": "Status at a glance", "what": "kubectl cnpg status pg-main",
                 "why": "<code>kubectl cnpg status</code> is the one command to learn: instances, roles, replication lag, WAL archiving, certificates.",
                 "cmd": "kubectl cnpg status pg-main",
                 "watch": {"cluster": "pg-main", "every": 1},   # Run repeats the command every second, until the cluster is stable
                 "note": "While the cluster is still coming up, this output refreshes every second by itself. It stops when all instances are ready and the "
                         "cluster is healthy, or when you press Stop."},
                {"id": "2.3", "title": "Services and a first query", "what": "kubectl get svc, a first query through the -rw service",
                 "why": "The operator created three services. <code>-rw</code> points at the primary only, <code>-ro</code> at the replicas only, "
                        "<code>-r</code> at any instance. Then connect with "
                        "<code>kubectl cnpg psql</code>, which opens <code>psql</code> on the primary, and ask a question.",
                 "cmd": "kubectl get svc -l cnpg.io/cluster=pg-main\n\necho\n"
                        + PSQL_MAIN + " -c \"select current_user, pg_is_in_recovery() as is_replica, version()\"",
                 "note": "Want to try more queries? Open the <b>SQL Console</b> in the top bar: it runs <code>psql</code> on any instance. "
                         "From your own machine, the NodePort service <code>pg-main-rw-np</code> is published on <code>localhost:15432</code>."},
                {"id": "2.4", "title": "Insert data and watch it replicate", "what": "CREATE TABLE and INSERT on the primary, SELECT on every instance",
                 "done": lambda s: bool(cl(s, "pg-main") and (cl(s, "pg-main")["rows"] or 0) > 1000),
                 "why": "Create a table and load 100 000 rows on the primary. The loop then asks every instance directly: "
                        "the replicas are in recovery and hold the same rows. Look at the LSNs moving in the <b>Live cluster</b> panel.",
                 "cmd": f"""{PSQL_MAIN} <<'SQL'
CREATE TABLE IF NOT EXISTS events(id bigserial PRIMARY KEY, ts timestamptz DEFAULT now(), src text, payload text);
GRANT ALL ON events, events_id_seq TO app;                      -- the application user will write here too
INSERT INTO events(src, payload) SELECT 'seed', md5(random()::text) || md5(random()::text) FROM generate_series(1, 100000);
SELECT application_name AS replica, state, sync_state, pg_wal_lsn_diff(sent_lsn, replay_lsn) AS lag_bytes FROM pg_stat_replication;
SQL

for p in $(kubectl get pods -l cnpg.io/cluster=pg-main -o name | sed 's|pod/||'); do
  echo -n "$p: "; kubectl exec $p -c postgres -- psql -U postgres -d app -Atc "select 'in_recovery=' || pg_is_in_recovery() || ' rows=' || count(*) from events"
done"""},
                {"id": "2.5", "title": "Run an application against it", "what": "Deployment app-writer: psql INSERT loop with counters", "done": has("deployments", "app-writer"),
                 "why": "A small writer pod, inside the cluster, inserts rows through the <code>pg-main-rw</code> service (its <code>PGHOST</code>) every half second. "
                        "It is your witness during failover, upgrades and restores. It shows up in the <b>Live cluster</b> panel with a line to whichever pod is primary.",
                 "cmd": """kubectl apply -f - <<'EOF'
apiVersion: apps/v1
kind: Deployment
metadata: { name: app-writer }
spec:
  replicas: 1
  selector: { matchLabels: { app: app-writer } }
  template:
    metadata: { labels: { app: app-writer } }
    spec:
      containers:
      - name: writer
        image: @PG_REPO@:@PG_FROM_TAG@
        env:
        - { name: PGPASSWORD, valueFrom: { secretKeyRef: { name: pg-main-app, key: password } } }
        - { name: PGCONNECT_TIMEOUT, value: "3" }
        - { name: PGHOST, value: pg-main-rw }        # where the writer connects: step 2.8 points it at the pooler
        command:
        - bash
        - -c
        - |
          # one line per attempt: the result, then the counters since this pod started (down = seconds since the last
          # successful write, gap = the last outage of 2 s or more, max = the longest outage so far)
          fmt() { printf '%d.%d' $(($1 / 1000)) $(($1 % 1000 / 100)); }
          ok=0; failed=0; gap=0; max=0; last=$(date +%s%3N)
          while true; do
            r=$(timeout 5 psql -qAt -U app -d app -c "SET statement_timeout = '3s'" -c "INSERT INTO events(src, payload) VALUES ('app', md5(random()::text)) RETURNING (SELECT count(*) FROM events) || ' rows, written on ' || inet_server_addr()" 2>&1 | tail -1)
            now=$(date +%s%3N); d=$((now - last)); [ $d -gt $max ] && max=$d
            case "$r" in
              *"written on"*) ok=$((ok + 1)); [ $d -ge 2000 ] && gap=$d; last=$now; d=0 ;;
              *) failed=$((failed + 1)); r="${r:-write failed: no answer in 5 s}" ;;
            esac
            echo "$(date +%T)  $r  ok=$ok failed=$failed down=$(fmt $d) gap=$(fmt $gap) max=$(fmt $max)"
            sleep 0.5
          done
EOF

kubectl rollout status deploy/app-writer --timeout=120s
sleep 4; kubectl logs deploy/app-writer --tail=5""",
                 "note": "Every line is one attempt: a committed write and the IP of the pod that took it, or the error. The numbers at the end are counted since this pod started: <code>failed</code> counts attempts, not lost writes (an insert that timed out may still have committed), <code>down</code> is the time since the last successful write, <code>gap</code> the last outage of 2 s or more. The Live cluster panel shows them under the app-writer pill."},
                {"id": "2.6", "title": "Scale out: add a replica", "what": "kubectl scale cluster --replicas=4", "done": healthy("pg-main", 4),
                 "why": "<code>Cluster</code> supports the <code>scale</code> subresource, so plain <code>kubectl scale</code> works. "
                        "The operator takes a base backup of the primary and starts a fourth instance from it.",
                 "cmd": "kubectl scale cluster pg-main --replicas=4",
                 "note": "Watch the <b>Live cluster</b> panel: a join job pod clones the primary, then the fourth instance appears and starts streaming."},
                {"id": "2.7", "title": "Scale back down", "what": "kubectl scale cluster --replicas=3",
                 "why": "The highest-numbered replica is removed, together with its volume. The writer never notices.",
                 "cmd": "kubectl scale cluster pg-main --replicas=3",
                 "note": "Watch the <b>Live cluster</b> panel: the fourth instance shuts down and disappears, and its volume goes with it."},
                {"id": "2.8", "title": "Connection pooling with PgBouncer", "what": "Pooler (PgBouncer), then PGHOST of the writer set to it", "done": lambda s: has("poolers", "pooler-rw")(s) and (s.get("app") or {}).get("host") == "pooler-rw",
                 "why": "A <code>Pooler</code> is a managed PgBouncer in front of the cluster. It follows the primary automatically. "
                        "Two instances so that the pooler itself survives a pod restart. Then the writer from step 2.5 is pointed at it.",
                 "cmd": """kubectl apply -f - <<'EOF'
apiVersion: postgresql.cnpg.io/v1
kind: Pooler
metadata: { name: pooler-rw }
spec:
  cluster: { name: pg-main }
  instances: 2
  type: rw
  pgbouncer:
    poolMode: session
    parameters: { max_client_conn: "1000", default_pool_size: "10" }
EOF

until kubectl get deploy/pooler-rw >/dev/null 2>&1; do sleep 1; done
kubectl rollout status deploy/pooler-rw --timeout=120s
kubectl get pooler,svc -l cnpg.io/cluster=pg-main

kubectl set env deploy/app-writer PGHOST=pooler-rw
kubectl rollout status deploy/app-writer --timeout=120s""",
                 "note": "The last two commands point the writer at <code>pooler-rw</code> instead of <code>pg-main-rw</code>. "
                         "Watch the <b>Live cluster</b> panel: before, the writer's arrow bypasses the pooler; now it goes through it."},
                {"id": "2.9", "title": "Metrics, out of the box", "what": "read the :9187 exporter through the API proxy",
                 "why": "Every instance exposes Prometheus metrics on port 9187. Here they are fetched through the Kubernetes API proxy. "
                        "In production a <code>PodMonitor</code> feeds Prometheus and the CloudNativePG Grafana dashboard.",
                 "cmd": "POD=$(kubectl get cluster pg-main -o jsonpath='{.status.currentPrimary}')\n"
                        "kubectl get --raw /api/v1/namespaces/demo/pods/$POD:9187/proxy/metrics \\\n"
                        "  | grep -E '^(cnpg_collector_up|cnpg_pg_replication_lag|cnpg_collector_pg_wal_archive_status|cnpg_pg_database_size_bytes\\{datname=\"app\"\\})'"},
            ],
        },
        # ═══════════════════════════ 3 · BACKUP ═══════════════════════════
        {
            "id": "backup", "nav": "Backup", "icon": "security",
            "eyebrow": "Step 4 · Barman Cloud",
            "title": "Backup: WAL archive plus base backups, in S3",
            "lede": "A backup is two things: a copy of the data files (the base backup) and an unbroken chain of WAL since then. "
                    "Together they let you restore to any moment. The Barman Cloud plugin does both, from a sidecar, to object storage.",
            "concepts": [
                {"h": "WAL archiving", "p": "Every completed 16 MB WAL segment is compressed and uploaded. This is continuous: "
                    "the archive is only ever one segment behind."},
                {"h": "Base backup", "p": "A physical copy of the data directory, taken online from the primary or a standby. "
                    "No locks, no downtime."},
                {"h": "Recoverability window", "p": "The cluster publishes the first point you can restore to and the last backup. "
                    "Retention policy removes what falls outside the window."},
            ],
            "docs": [("Backup", f"{DOCS}/backup/"), ("Barman Cloud plugin", "https://cloudnative-pg.io/plugin-barman-cloud/")],
            "steps": [
                {"id": "4.1", "title": "Is WAL being archived?", "what": "pg_switch_wal() and pg_stat_archiver",
                 "why": "Postgres reports every archived segment in <code>pg_stat_archiver</code>. The cluster also carries a "
                        "<code>ContinuousArchiving</code> condition. Switch the WAL once to make it visible right now.",
                 "cmd": f"""{PSQL_MAIN} -c "select pg_switch_wal()" -c "select pg_sleep(3)" \\
  -c "select archived_count, failed_count, last_archived_wal, last_archived_time from pg_stat_archiver"

kubectl get cluster pg-main -o jsonpath='{{.status.conditions[?(@.type=="ContinuousArchiving")].message}}'; echo""",
                 "note": "In the <b>Live cluster</b> panel a gold line runs from the primary to S3: that is the WAL archive."},
                {"id": "4.2", "title": "Take a backup", "what": "Backup resource with the Barman Cloud plugin", "done": backup_done("pg-main", "barman"),
                 "why": "A <code>Backup</code> object asks the plugin for a base backup. Online, no downtime. Every run creates a new one (<code>generateName</code>), "
                        "so you can take as many as you like. Watch the red line in the <b>Live cluster</b> panel: that is the base backup on its way to S3.",
                 "note": "The default <code>target</code> is <code>prefer-standby</code>: a replica does the work and the primary is not disturbed. "
                         "On a quiet demo database that backup waits up to <code>archive_timeout</code> (5 minutes) for a WAL segment to close, so we ask the primary, which can switch the segment itself.",
                 "cmd": """BACKUP=$(kubectl create -o name -f - <<'EOF'
apiVersion: postgresql.cnpg.io/v1
kind: Backup
metadata: { generateName: backup- }      # a fresh name on every run: run this step again for another backup
spec:
  cluster: { name: pg-main }
  method: plugin
  target: primary                    # the default is prefer-standby, see the note below
  pluginConfiguration: { name: barman-cloud.cloudnative-pg.io }
EOF
)
echo "Created $BACKUP"

kubectl wait --for=jsonpath='{.status.phase}'=completed $BACKUP --timeout=300s

# a base backup is only restorable once the WAL that ends it is archived: close the segment and wait for it
SEG=$(kubectl cnpg psql pg-main -- -d app -Atc "select pg_walfile_name(pg_switch_wal())")
until [ "$(kubectl cnpg psql pg-main -- -d app -Atc "select last_archived_wal >= '$SEG' from pg_stat_archiver")" = t ]; do sleep 2; done
echo "WAL up to $SEG is in the archive"

kubectl get backup"""},
                {"id": "4.3", "title": "Describe it", "what": "kubectl get backup -o yaml",
                 "why": "Where it ran, when it started and stopped, and the begin and end WAL positions that bound the backup.",
                 "cmd": "kubectl get $(kubectl get backup -o name --sort-by=.metadata.creationTimestamp | tail -1) -o yaml | sed -n '/^status:/,$p'",
                 "note": "This describes the most recent backup. Take more in step 4.2 and run this again to compare."},
                {"id": "4.4", "title": "Backups on a schedule", "what": "ScheduledBackup (cron) with the plugin", "done": has("sched", "daily-backup"),
                 "why": "<code>ScheduledBackup</code> takes a backup on a cron schedule (six fields: seconds first). Retention is a property of the "
                        "ObjectStore: <code>30d</code> here.",
                 "cmd": """kubectl apply -f - <<'EOF'
apiVersion: postgresql.cnpg.io/v1
kind: ScheduledBackup
metadata: { name: daily-backup }
spec:
  schedule: "0 0 2 * * *"            # every day at 02:00:00
  backupOwnerReference: self
  cluster: { name: pg-main }
  method: plugin
  target: primary
  pluginConfiguration: { name: barman-cloud.cloudnative-pg.io }
EOF

kubectl get scheduledbackup"""},
                {"id": "4.5", "title": "What is in the bucket?", "what": "list the bucket directory in the RustFS pod",
                 "why": "The plugin lays out one folder per cluster: <code>base/</code> holds the backups, <code>wals/</code> the archive. "
                        "The ObjectStore status shows the oldest moment you can recover to.",
                 "cmd": "kubectl exec -n default deploy/rustfs -c rustfs -- find /data/barman-bucket/pg-main -maxdepth 2 | sort\n\n"
                        "kubectl exec -n default deploy/rustfs -c rustfs -- du -sh /data/barman-bucket/pg-main/base /data/barman-bucket/pg-main/wals\n\n"
                        "kubectl get objectstore barman-store -o jsonpath='{.status.serverRecoveryWindow}'; echo",
                 "note": "The recovery window is reported by the plugin on the <code>ObjectStore</code>. It also shows in the <b>Live cluster</b> panel as <i>recover from</i>."},
            ],
        },
        # ═══════════════════════════ 4 · RECOVERY ═══════════════════════════
        {
            "id": "recovery", "nav": "Recovery", "icon": "runtime",
            "eyebrow": "Step 5 · Getting it back",
            "title": "Recovery: restore, and travel in time",
            "lede": "Recovery never touches the original. You ask for a <i>new</i> cluster that bootstraps from the archive. "
                    "Stop at the end of the WAL, or at the exact second before somebody made a mistake.",
            "concepts": [
                {"h": "Bootstrap from recovery", "p": "A new <code>Cluster</code> with <code>bootstrap.recovery</code> pulls the base backup and replays WAL. "
                    "The source is just another object store."},
                {"h": "Point in time", "p": "<code>recoveryTarget.targetTime</code> stops replay at a timestamp. "
                    "Everything committed before it is there, nothing after."},
                {"h": "Safe by design", "p": "The original cluster keeps running. You compare, copy the data you need, "
                    "or cut over deliberately."},
            ],
            "docs": [("Recovery", f"{DOCS}/recovery/")],
            "steps": [
                {"id": "5.1", "title": "Restore the latest state into a new cluster", "what": "Cluster with bootstrap.recovery from the object store", "done": healthy("pg-restore"),
                 "why": "<code>externalClusters</code> names the source: the Barman Cloud plugin, the ObjectStore and the <code>serverName</code> folder. "
                        "No target means: replay all the WAL there is. Watch the <b>Live cluster</b> panel: a recovery job pod, then the new instance.",
                 "cmd": """SEG=$(kubectl cnpg psql pg-main -- -d app -Atc "select pg_walfile_name(pg_switch_wal())")
until [ "$(kubectl cnpg psql pg-main -- -d app -Atc "select last_archived_wal >= '$SEG' from pg_stat_archiver")" = t ]; do sleep 2; done
echo "WAL up to $SEG is in the archive"

kubectl apply -f - <<'EOF'
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata: { name: pg-restore }
spec:
  instances: 1
  imageCatalogRef: { apiGroup: postgresql.cnpg.io, kind: ClusterImageCatalog, name: postgresql, major: @PG_FROM_MAJOR@ }
  storage: { size: 1Gi }
  affinity:
    nodeSelector: { workload: postgres }
  bootstrap:
    recovery:
      source: origin
      database: app
      owner: app
  externalClusters:
  - name: origin
    plugin:
      name: barman-cloud.cloudnative-pg.io
      parameters: { barmanObjectName: barman-store, serverName: pg-main }
EOF

kubectl wait --for=condition=Ready cluster/pg-restore --timeout=420s

echo "restored:"; kubectl cnpg psql pg-restore -- -d app -Atc "select count(*) || ' rows in events' from events"
echo "original:"; kubectl cnpg psql pg-main    -- -d app -Atc "select count(*) || ' rows in events' from events" """,
                 "note": "The first lines make sure the end of the last backup is in the archive. The restore has fewer rows than the original: rows the writer added after the last archived WAL segment are not in S3 yet. "
                         "That gap is exactly what Klio's WAL streaming closes in the last tab."},
                {"id": "5.2", "title": "Remove the restored cluster", "what": "kubectl delete cluster pg-restore",
                 "why": "It has served its purpose. Deleting a cluster deletes its pods and volumes.",
                 "cmd": "kubectl delete cluster pg-restore\n\nkubectl get cluster"},
                {"id": "5.3", "title": "Create something worth recovering", "what": "CREATE TABLE orders and pitr_mark, INSERT two orders",
                 "why": "Two good orders, five seconds apart. We note the exact time after the second one in a table that nobody will touch. "
                        "That timestamp is where we will travel back to.",
                 "cmd": f"""{PSQL_MAIN} <<'SQL'
CREATE TABLE IF NOT EXISTS orders(id serial PRIMARY KEY, note text, ts timestamptz DEFAULT clock_timestamp());
CREATE TABLE IF NOT EXISTS pitr_mark(ts timestamptz);
TRUNCATE orders, pitr_mark;
INSERT INTO orders(note) VALUES ('order 1');
SELECT pg_sleep(5);
INSERT INTO orders(note) VALUES ('order 2');
INSERT INTO pitr_mark SELECT clock_timestamp();
SELECT * FROM orders;
SELECT ts AS "we will travel back to" FROM pitr_mark;
SQL"""},
                {"id": "5.4", "title": "Oops", "what": "DELETE FROM orders, then pg_switch_wal()", "danger": True,
                 "why": "A mistake that every team makes once: a <code>DELETE</code> without a <code>WHERE</code>. "
                        "Then switch the WAL so the segment that holds the mistake is archived too: from here on, the archive knows everything.",
                 "cmd": f"""sleep 5
{PSQL_MAIN} <<'SQL'
DELETE FROM orders;
SELECT count(*) AS orders_left FROM orders;
SELECT pg_switch_wal();
SQL
sleep 8""",
                 "note": "The table is empty on the primary and on every replica. Replication faithfully copied the mistake. Only a backup can undo it."},
                {"id": "5.5", "title": "Point-in-time recovery", "what": "Cluster with recoveryTarget.targetTime, then a SELECT proof", "done": healthy("pg-pitr"),
                 "why": "Same recipe as before, plus a <code>recoveryTarget</code>. The target time is read from the marker table with a command substitution, "
                        "so what you see below is the manifest that is applied.",
                 "cmd": """TARGET=$(kubectl cnpg psql pg-main -- -d app -Atc "select ts from pitr_mark")
echo "recovering to: $TARGET"

kubectl apply -f - <<EOF
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata: { name: pg-pitr }
spec:
  instances: 1
  imageCatalogRef: { apiGroup: postgresql.cnpg.io, kind: ClusterImageCatalog, name: postgresql, major: @PG_FROM_MAJOR@ }
  storage: { size: 1Gi }
  affinity:
    nodeSelector: { workload: postgres }
  bootstrap:
    recovery:
      source: origin
      database: app
      owner: app
      recoveryTarget:
        targetTime: "$TARGET"
  externalClusters:
  - name: origin
    plugin:
      name: barman-cloud.cloudnative-pg.io
      parameters: { barmanObjectName: barman-store, serverName: pg-main }
EOF

kubectl wait --for=condition=Ready cluster/pg-pitr --timeout=420s

echo "--- pg-pitr (recovered to just before the mistake):"
kubectl cnpg psql pg-pitr -- -d app -c "select * from orders"
echo "--- proof: both orders, none newer than the target time:"
kubectl cnpg psql pg-pitr -- -d app -Atc "select 'recovered_ok = ' || (count(*) = 2 and max(ts) <= '$TARGET')::text from orders"
echo "--- pg-main (the original, after the mistake):"
kubectl cnpg psql pg-main -- -d app -c "select count(*) as orders from orders" """,
                 "note": "<code>recovered_ok = true</code> says it in one line: exactly the two orders, and none written after the target time. The original <code>pg-main</code> has none left. From here you would copy the rows back, or promote the recovered cluster."},
                {"id": "5.6", "title": "Clean up the recovered cluster", "what": "kubectl delete cluster pg-pitr",
                 "why": "Back to one cluster, and ready for the next tabs.",
                 "cmd": "kubectl delete cluster pg-pitr\n\nkubectl get cluster"},
            ],
        },
    ]


def tabs_more():
    from content_more import tabs as more
    return more()


def tabs_ext():
    from content_ext import tabs as ext
    return ext()


def fill(x):
    """Replace the @PG_..@ tokens in every string of a tab, step or note (callables such as `done` are left alone)."""
    if isinstance(x, str):
        for k, v in TOKENS.items():
            x = x.replace(k, v)
        return x
    if isinstance(x, list):
        return [fill(i) for i in x]
    if isinstance(x, tuple):
        return tuple(fill(i) for i in x)
    if isinstance(x, dict):
        return {k: fill(v) for k, v in x.items()}
    return x


def all_tabs():
    base = tabs()          # platform, cluster, backup, recovery: the extensions tab goes after the cluster tab
    return fill(base[:2] + tabs_ext() + base[2:] + tabs_more())


def render():
    out = []
    for t in all_tabs():
        steps = [{k: v for k, v in s.items() if not callable(v)} | {"has_done": callable(s.get("done"))} for s in t["steps"]]
        out.append({**{k: v for k, v in t.items() if k != "steps"}, "steps": steps})
    return {"tabs": out}


_DONE = None


def evaluate_done(state):
    global _DONE
    if _DONE is None:
        _DONE = [(s["id"], s["done"]) for t in all_tabs() for s in t["steps"] if callable(s.get("done"))]
    res = {}
    for sid, fn in _DONE:
        try:
            res[sid] = bool(fn(state))
        except Exception:  # noqa: BLE001
            res[sid] = False
    return res
