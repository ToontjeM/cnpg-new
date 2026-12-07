"""Tabs 6-8: availability, upgrades and Klio. See content.py for the conventions."""
from content import cl, healthy, has, backup_done, major, PSQL_MAIN, PGIMG, KLIO, CNPG, DOCS, PG_MINOR_TAG, PG_TO_MAJOR, SETTLE

LABELS = "-L cnpg.io/instanceRole"
RUNNING_PG = "kubectl get pods -l cnpg.io/cluster=pg-main " + LABELS


def klio_server_ready(name):
    return lambda s: any(p["kind"] == "klio" and p["name"].startswith(name) and p["ready"] for p in s.get("pods", []))


def rows_at_least(name, n):
    return lambda s: bool(cl(s, name) and (cl(s, name)["rows"] or 0) >= n)


# Klio and Barman clusters for the comparison, shared by several steps
KLIO_RESTORE_CFG = """apiVersion: klio.cnpg.io/v1alpha1
kind: PluginConfiguration
metadata: { name: klio-restore-config }
spec:
  serverAddress: klio-server.klio
  clientSecretName: pg-klio-klio-user
  serverSecretName: klio-server-tls
  clusterName: pg-klio                    # whose backups to read"""


def tabs():
    return [
        # ═══════════════════════════ 5 · AVAILABILITY ═══════════════════════════
        {
            "id": "ha", "nav": "Availability", "icon": "network",
            "eyebrow": "Step 6 · When things break",
            "title": "Availability: break it, and watch it heal",
            "lede": "High availability is not a feature you switch on, it is what the operator does all day. "
                    "Kill the primary, switch over on purpose, fence an instance, put the whole cluster to sleep. "
                    "The <b>app-writer</b> keeps a record of every second.",
            "concepts": [
                {"h": "Failover", "p": "If the primary stops, the operator promotes the most advanced replica, repoints the <code>-rw</code> service "
                    "and rebuilds the lost instance as a replica. No human, no script."},
                {"h": "Switchover", "p": "A planned promotion, for maintenance. Same mechanism, but graceful: the old primary is demoted and rejoins as a replica."},
                {"h": "Fencing and hibernation", "p": "Fencing isolates one instance for debugging without restarting it. "
                    "Hibernation removes the pods and keeps the volumes: a database that costs nothing while idle."},
            ],
            "docs": [("Failure modes", f"{DOCS}/failure_modes/"), ("Fencing", f"{DOCS}/fencing/"), ("Hibernation", f"{DOCS}/declarative_hibernation/")],
            "steps": [
                {"id": "6.1", "title": "Watch the writer", "what": "kubectl logs of the writer, kubectl get pods", "done": lambda s: any(p["kind"] == "app" and p["ready"] for p in s.get("pods", [])),
                 "why": "Before we break anything: the writer inserts a row every half second and prints the IP of the pod that took it. "
                        "If you skipped step 2.5, run that first.",
                 "cmd": "kubectl logs deploy/app-writer --tail=6\n\nkubectl get pods -l cnpg.io/cluster=pg-main -o wide " + LABELS},
                {"id": "6.2", "title": "Failover: kill the primary", "what": "kubectl delete pod and pvc of the primary, --force", "danger": True,
                 "why": "Delete the primary's pod <i>and</i> its volume, without grace. This is the worst day: the data of that instance is gone. "
                        "Watch the <b>Live cluster</b> panel: a replica turns gold, the writer line jumps to it, and a new replica is cloned from the new primary.",
                 "cmd": """PRIMARY=$(kubectl get cluster pg-main -o jsonpath='{.status.currentPrimary}')
echo "Primary is $PRIMARY. Deleting its pod and its volume."
kubectl delete pod/$PRIMARY pvc/$PRIMARY --force --grace-period=0 --wait=false

until [ "$(kubectl get cluster pg-main -o jsonpath='{.status.currentPrimary}')" != "$PRIMARY" ]; do sleep 1; done
echo "New primary: $(kubectl get cluster pg-main -o jsonpath='{.status.currentPrimary}')"

kubectl wait --for=condition=Ready cluster/pg-main --timeout=300s
echo; kubectl get pods -l cnpg.io/cluster=pg-main -L cnpg.io/instanceRole
echo; echo "Writes that failed or stalled during the failover:"; kubectl logs deploy/app-writer --since=90s | grep -v 'written on' | head -5
echo; echo "writer counters (since the writer started):"; kubectl logs deploy/app-writer --tail=1
echo; echo "And now:"; kubectl logs deploy/app-writer --tail=3""",
                 "note": "A few writes may have failed or stalled for a moment. None that were acknowledged are lost: a synchronous replica had them."},
                {"id": "6.3", "title": "Switchover: promote a replica on purpose", "what": "kubectl cnpg promote to a replica",
                 "why": "<code>kubectl cnpg promote</code> is the planned version. Pick any replica and make it the primary.",
                 "cmd": """TARGET=$(kubectl get pods -l cnpg.io/cluster=pg-main,cnpg.io/instanceRole=replica -o jsonpath='{.items[0].metadata.name}')
kubectl cnpg promote pg-main $TARGET
kubectl wait --for=jsonpath='{.status.currentPrimary}'=$TARGET cluster/pg-main --timeout=120s
kubectl wait --for=condition=Ready cluster/pg-main --timeout=300s
kubectl get pods -l cnpg.io/cluster=pg-main -L cnpg.io/instanceRole
echo; echo "writer counters (since the writer started):"; kubectl logs deploy/app-writer --tail=1"""},
                {"id": "6.4", "title": "Rolling restart", "what": "kubectl cnpg restart pg-main",
                 "why": "Change of a parameter that needs a restart, or just a restart: the operator restarts the replicas one at a time, "
                        "then <b>switches over</b> to an updated replica and restarts the old primary last. That is "
                        "<code>primaryUpdateMethod: switchover</code>, set in step 2.1. The default, <code>restart</code>, restarts the primary in place: "
                        "the database is down until it has shut down, and with open connections that can take minutes.",
                 "cmd": "kubectl cnpg restart pg-main\n\nsleep 8\nkubectl wait --for=condition=Ready cluster/pg-main --timeout=600s\nkubectl get pods -l cnpg.io/cluster=pg-main -L cnpg.io/instanceRole\necho; echo \"writer counters (since the writer started):\"; kubectl logs deploy/app-writer --tail=1",
                 "note": "Watch the <b>Live cluster</b> panel: the replicas restart one by one, then a replica turns gold and becomes the new primary. Compare the writer's <code>gap</code> with the failover in 6.2 and the switchover in 5.3."},
                {"id": "6.5", "title": "Fence a replica", "what": "kubectl cnpg fencing on, one replica",
                 "why": "A fenced instance has Postgres shut down but the pod stays up, so you can inspect its volume. It is excluded from the services and "
                        "from the cluster's health. Look for the lock in the panel.",
                 "cmd": """REPLICA=$(kubectl get pods -l cnpg.io/cluster=pg-main,cnpg.io/instanceRole=replica -o jsonpath='{.items[0].metadata.name}')
kubectl cnpg fencing on pg-main $REPLICA
sleep 6
kubectl get pods -l cnpg.io/cluster=pg-main -L cnpg.io/instanceRole
kubectl get cluster pg-main -o jsonpath='{.metadata.annotations.cnpg\\.io/fencedInstances}'; echo"""},
                {"id": "6.6", "title": "Remove the fence", "what": "kubectl cnpg fencing off '*'",
                 "why": "One command, and the instance catches up from the primary.",
                 "cmd": "kubectl cnpg fencing off pg-main '*'\n\nsleep 4\nkubectl wait --for=condition=Ready cluster/pg-main --timeout=300s\nkubectl get pods -l cnpg.io/cluster=pg-main -L cnpg.io/instanceRole"},
                {"id": "6.7", "title": "Fence the primary", "what": "kubectl cnpg fencing on, the primary", "danger": True,
                 "why": "Fencing the primary is a different story: nothing is promoted. Postgres on the primary shuts down, <b>no failover happens</b>, "
                        "and applications are interrupted until you lift the fence. Use it only when you must be sure nothing can change data on that pod.",
                 "cmd": """PRIMARY=$(kubectl get cluster pg-main -o jsonpath='{.status.currentPrimary}')
kubectl cnpg fencing on pg-main $PRIMARY
sleep 8
kubectl logs deploy/app-writer --tail=3""",
                 "note": "Watch the <b>Live cluster</b> panel: the primary gets its lock, no replica turns gold, and the writer stops writing."},
                {"id": "6.8", "title": "Lift the primary's fence", "what": "kubectl cnpg fencing off '*'",
                 "why": "The same command as before. The primary starts again as the primary, without a failover, and the writer carries on.",
                 "cmd": "kubectl cnpg fencing off pg-main '*'\n\nsleep 4\nkubectl wait --for=condition=Ready cluster/pg-main --timeout=300s\nkubectl logs deploy/app-writer --tail=3"},
                {"id": "6.9", "title": "Hibernate the cluster", "what": "kubectl cnpg hibernate on pg-main",
                 "why": "The pods are deleted, the volumes stay. The cluster's state is saved in an annotation. The writer will complain: nobody is home.",
                 "cmd": "kubectl cnpg hibernate on pg-main\n\nsleep 8\nkubectl get pods,pvc -l cnpg.io/cluster=pg-main\nkubectl get cluster pg-main -o jsonpath='{.metadata.annotations.cnpg\\.io/hibernation}'; echo",
                 "note": "In the panel the pods are gone and only the dashed volumes remain."},
                {"id": "6.10", "title": "Wake it up", "what": "kubectl cnpg hibernate off pg-main",
                 "why": "Same data, same identity. The operator starts the primary from its volume and re-attaches the replicas.",
                 "cmd": "kubectl cnpg hibernate off pg-main\n\nsleep 8\nkubectl wait --for=condition=Ready cluster/pg-main --timeout=420s\nkubectl get pods -l cnpg.io/cluster=pg-main -L cnpg.io/instanceRole\nkubectl logs deploy/app-writer --tail=3"},
            ],
        },
        # ═══════════════════════════ 6 · UPGRADES ═══════════════════════════
        {
            "id": "upgrade", "nav": "Upgrades", "icon": "applications",
            "eyebrow": "Step 7 · Keeping current",
            "title": "Upgrades: minor, major and the operator itself",
            "lede": "Three different upgrades, three one-line changes. Minor updates roll through the replicas. Major upgrades run in place with "
                    "<code>pg_upgrade</code>. The operator upgrades its instances without restarting Postgres.",
            "concepts": [
                {"h": "Minor update", "p": "Change the image in the catalog. Replicas are updated one by one, then the primary is switched over and updated."},
                {"h": "Major upgrade", "p": "Change <code>major</code> in the cluster. The operator stops the cluster, runs <code>pg_upgrade</code> in a job, "
                    "and starts it again on the new version. Replicas are recreated from the upgraded primary."},
                {"h": "Operator upgrade", "p": "Apply the new release. The instance manager inside every pod is updated in place, "
                    "without restarting Postgres."},
            ],
            "docs": [("Rolling updates", f"{DOCS}/rolling_update/"), ("In-place major upgrade", f"{DOCS}/postgres_upgrades/")],
            "steps": [
                {"id": "7.1", "title": "Minor update: @PG_FROM_TAG@ to @PG_MINOR_TAG@", "what": "edit the ClusterImageCatalog: the image of one major", "done": lambda s: bool(cl(s, "pg-main") and cl(s, "pg-main")["image"].startswith((PG_MINOR_TAG, PG_TO_MAJOR))),
                 "why": "Only the catalog changes: <code>major: @PG_FROM_MAJOR@</code> now means @PG_MINOR_TAG@. Every cluster that follows the catalog rolls. "
                        "In the <b>Live cluster</b> panel the image tags flip one pod at a time: replicas first, the primary last.",
                 "cmd": f"""kubectl apply -f - <<'EOF'
apiVersion: postgresql.cnpg.io/v1
kind: ClusterImageCatalog
metadata:
  name: postgresql
spec:
  images:
  - major: @PG_FROM_MAJOR@
    image: {PGIMG}:@PG_MINOR_TAG@          # was @PG_FROM_TAG@
  - major: @PG_KLIO_MAJOR@
    image: {PGIMG}:@PG_KLIO_TAG@
EOF

kubectl wait --for=jsonpath='{{.status.image}}'={PGIMG}:@PG_MINOR_TAG@ cluster/pg-main --timeout=60s
sleep 5
kubectl wait --for=condition=Ready cluster/pg-main --timeout=900s
kubectl get pods -l cnpg.io/cluster=pg-main -o custom-columns='NAME:.metadata.name,ROLE:.metadata.labels.cnpg\\.io/instanceRole,IMAGE:.spec.containers[0].image'"""},
                {"id": "7.2", "title": "Before a major upgrade: take the extensions out", "what": "drop the extensions and remove their image volumes from pg-main",
                 "danger": True,
                 "why": "An extension image is built for <b>one</b> Postgres major (the <code>-18-trixie</code> in its tag), and <code>pg_upgrade</code> needs the extension "
                        "for the new major too. PostGIS has a @PG_TO_MAJOR@ build, TimescaleDB has none yet, so the next step cannot run with TimescaleDB in place. "
                        "This step undoes tab 3: drop the table that depends on TimescaleDB, let a <code>Database</code> resource drop both extensions "
                        "(<code>ensure: absent</code>), then remove the extension images from the <code>Cluster</code> (<code>null</code> deletes a field in a merge patch). "
                        "It is a rolling update again. <code>max_locks_per_transaction</code> stays at 128 on purpose: a replica refuses to start with a lower value than its primary has, "
                        "and the primary still runs with 128 until it restarts. If you skipped tab 3, this step changes nothing.",
                 "cmd": """kubectl cnpg psql pg-main -- -d app -c "DROP TABLE IF EXISTS sensor"        # an extension cannot be dropped while a table uses it

kubectl apply -f - <<'EOF'
apiVersion: postgresql.cnpg.io/v1
kind: Database
metadata: { name: pg-main-app-db }
spec:
  cluster: { name: pg-main }
  name: app
  owner: app
  extensions:
  - { name: timescaledb, ensure: absent }
  - { name: postgis, ensure: absent }
EOF
until [ "$(kubectl get database pg-main-app-db -o jsonpath='{.status.extensions[?(@.applied==true)].name}')" = "timescaledb postgis" ]; do sleep 1; done
kubectl delete database pg-main-app-db

kubectl patch cluster pg-main --type merge -p '{"spec":{"postgresql":{"extensions":null,"shared_preload_libraries":null,"parameters":{"timescaledb.telemetry_level":null}}}}'

sleep 5
""" + SETTLE + """

kubectl cnpg psql pg-main -- -d app -c '\\dx'
kubectl get pods -l cnpg.io/cluster=pg-main -L cnpg.io/instanceRole""",
                 "note": "The data of the <code>events</code> table is untouched. After the major upgrade you would add the extensions back with the images of the new major."},
                {"id": "7.3", "title": "Major upgrade: Postgres @PG_FROM_MAJOR@ to @PG_TO_MAJOR@", "what": "patch imageCatalogRef.major: pg_upgrade in place", "danger": True, "done": major("pg-main", PG_TO_MAJOR),
                 "why": "One field. The operator takes the cluster offline, runs <code>pg_upgrade</code> in a job (look for the job pod), "
                        "and restarts it on Postgres @PG_TO_MAJOR@. The data is upgraded in place, then the replicas are cloned from the new primary.",
                 "cmd": """kubectl cnpg psql pg-main -- -d app -Atc "select 'before: ' || version()"

kubectl patch cluster pg-main --type merge -p '{"spec":{"smartShutdownTimeout":5,"imageCatalogRef":{"major":@PG_TO_MAJOR@}}}'

sleep 10
kubectl wait --for=condition=Ready cluster/pg-main --timeout=900s

kubectl cnpg psql pg-main -- -d app -Atc "select 'after:  ' || version()"
kubectl cnpg psql pg-main -- -d app -Atc "select count(*) || ' rows in events, all still there' from events"
kubectl get pods -l cnpg.io/cluster=pg-main -L cnpg.io/instanceRole""",
                 "note": "This is an offline upgrade: expect a short outage. The app-writer reconnects by itself. Follow it in the Live cluster panel and the Kubernetes events: the primary stops, the upgrade job runs, then the replicas are cloned. The patch also sets <code>smartShutdownTimeout: 5</code>: by default Postgres waits up to 3 minutes for connected clients (the app-writer and the poolers) to leave before it stops, which looks like a hang; with 5 s a stopping pod with a client connected took 7 s instead of 182 s on a laptop. Measured once on a laptop (2026-12-02, three instances, 100,000 rows): about 2 minutes, of which the upgrade job takes about 1 minute and the replica clones the rest."},
                {"id": "7.4", "title": "Is the backup chain still healthy?", "what": "kubectl cnpg status, the Continuous Backup section",
                 "why": "After <code>pg_upgrade</code> the cluster has a new system identifier, so it needs a clean place in the object store. "
                        "Check that WAL archiving is working, and take a backup of the new version.",
                 "cmd": """kubectl cnpg status pg-main | sed -n '/Continuous Backup/,/Streaming Replication/p'""",
                 "note": "See the next step if archiving reports a problem."},
                {"id": "7.5", "title": "Operator upgrade", "what": "kubectl apply --server-side of the next operator release",
                 "why": "Every pod reports which operator version its instance manager runs. Applying a newer release upgrades the operator, then the "
                        "instance managers in place. Here we re-apply the same release: point the URL at a newer one to upgrade for real.",
                 "cmd": f"""kubectl get pods -l cnpg.io/cluster=pg-main -o custom-columns='NAME:.metadata.name,OPERATOR:.metadata.annotations.cnpg\\.io/operatorVersion,ROLE:.metadata.labels.cnpg\\.io/instanceRole'

kubectl apply --server-side -f \\
  https://github.com/cloudnative-pg/cloudnative-pg/releases/download/v{CNPG}/cnpg-{CNPG}.yaml
kubectl rollout status deployment -n cnpg-system cnpg-controller-manager --timeout=300s"""},
            ],
        },
        # ═══════════════════════════ 7 · KLIO ═══════════════════════════
        {
            "id": "klio", "nav": "Klio", "icon": "agent_factory",
            "eyebrow": "Step 8 · The next generation",
            "title": "Klio: a backup server, not just a bucket",
            "lede": "Klio is experimental. Say so on stage. It turns backup into a tiered system: Postgres <i>streams</i> WAL to a server, "
                    "base backups are <i>deduplicated</i>, and S3 is only the second tier. One server can protect many clusters.",
            "concepts": [
                {"h": "Tier 1", "p": "Volumes next to the cluster, on a reserved node. WAL arrives over a replication stream the moment it is written, "
                    "so there is no 16 MB file to wait for. Base backups are deduplicated with Kopia."},
                {"h": "Tier 2", "p": "An encrypted, asynchronous copy in S3. If you lose the whole Klio server, a read-only DR server "
                    "can recover everything from this tier."},
                {"h": "Identity", "p": "Each cluster is identified by a client certificate (mutual TLS). One shared server, many tenants, "
                    "and a certificate for one cluster cannot read another's backups."},
            ],
            "docs": [("Klio", "https://github.com/cloudnative-pg/klio"), ("Barman Cloud plugin", "https://cloudnative-pg.io/plugin-barman-cloud/")],
            "steps": [
                {"id": "8.1", "title": "Install the Klio operator", "what": "helm upgrade --install klio-operator", "done": lambda s: s["ops"]["klio"],
                 "why": "A Helm chart, in the same namespace as the CloudNativePG operator. It brings two CRDs: <code>Server</code> and <code>PluginConfiguration</code>.",
                 "cmd": f"helm upgrade --install klio-operator \\\n  oci://ghcr.io/cloudnative-pg/klio-operator-chart --version {KLIO} \\\n"
                        "  --namespace cnpg-system --set prometheus.enable=false --wait --timeout 5m\n\nkubectl get crd | grep klio.cnpg.io"},
                {"id": "8.2", "title": "Certificates for mutual TLS", "what": "cert-manager Certificates for the Klio server and its client", "done": lambda s: {"klio-server-tls", "pg-klio-klio-user"} <= s.get("_names", {}).get("certs_ready", set()),
                 "why": "cert-manager issues a CA, the server certificate and one client certificate per cluster. The client certificate's "
                        "common name, <code>klio@pg-klio</code>, is the cluster's identity on the server.",
                 "cmd": """kubectl apply -f - <<'EOF'
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata: { name: klio-selfsigned }
spec: { selfSigned: {} }
---
apiVersion: cert-manager.io/v1
kind: Certificate
metadata: { name: klio-server-ca, namespace: cert-manager }
spec:
  commonName: klio-server-ca
  secretName: klio-server-ca
  isCA: true
  usages: [cert sign]
  issuerRef: { name: klio-selfsigned, kind: ClusterIssuer, group: cert-manager.io }
---
apiVersion: cert-manager.io/v1
kind: ClusterIssuer
metadata: { name: klio-ca }
spec: { ca: { secretName: klio-server-ca } }
---
apiVersion: cert-manager.io/v1
kind: Certificate
metadata: { name: klio-server-tls, namespace: klio }
spec:
  secretName: klio-server-tls
  commonName: klio-server
  dnsNames: [klio-server, klio-server.klio, klio-server.klio.svc, klio-server.klio.svc.cluster.local]
  usages: [server auth]
  issuerRef: { name: klio-selfsigned, kind: ClusterIssuer, group: cert-manager.io }
---
apiVersion: cert-manager.io/v1
kind: Certificate
metadata: { name: pg-klio-klio-user, namespace: demo }
spec:
  secretName: pg-klio-klio-user
  commonName: klio@pg-klio
  usages: [client auth]
  issuerRef: { name: klio-ca, kind: ClusterIssuer, group: cert-manager.io }
EOF

kubectl wait --for=condition=Ready certificate --all -A --timeout=180s"""},
                {"id": "8.3", "title": "Hand each side the certificate it needs", "what": "copy the CA and the certificates between namespaces", "done": has("secrets", "klio-server-tls"),
                 "why": "The server verifies clients against the CA, so the CA goes to the <code>klio</code> namespace. Clients verify the server, "
                        "so the server certificate goes to the application namespace. A plain copy of the Secrets.",
                 "cmd": """strip() { grep -vE '^\\s+(uid|resourceVersion|creationTimestamp|namespace):'; }

kubectl get secret klio-server-ca  -n cert-manager -o yaml | strip | kubectl apply -n klio -f -
kubectl get secret klio-server-tls -n klio         -o yaml | strip | kubectl apply -n demo -f -"""},
                {"id": "8.4", "title": "Deploy the Klio server on its reserved node", "what": "Server (klio.cnpg.io) pinned to the reserved node", "done": klio_server_ready("klio-server"),
                 "why": "Tier 1 on volumes, Tier 2 on S3, encrypted with an Age key. It tolerates the node's taint <i>and</i> requires the node label: "
                        "a toleration alone does not attract a pod. Result: Klio's compute and disks are physically apart from every Postgres pod. "
                        "Look at the gold node in the panel.",
                 "cmd": f"""kubectl apply -f - <<'EOF'
apiVersion: klio.cnpg.io/v1alpha1
kind: Server
metadata: {{ name: klio-server, namespace: klio }}
spec:
  image: ghcr.io/cloudnative-pg/klio:v{KLIO}
  imagePullPolicy: IfNotPresent
  tlsSecretName: klio-server-tls
  caSecretName: klio-server-ca
  queue:
    pvcTemplate: {{ accessModes: [ReadWriteOnce], resources: {{ requests: {{ storage: 100Mi }} }} }}
  tier1:
    cache:
      pvcTemplate: {{ accessModes: [ReadWriteOnce], resources: {{ requests: {{ storage: 2Gi }} }} }}
    data:
      pvcTemplate: {{ accessModes: [ReadWriteOnce], resources: {{ requests: {{ storage: 10Gi }} }} }}
    encryptionKeyFile: {{ fileReference: {{ volume: {{ secret: {{ secretName: klio-encryption-key-age }} }}, path: encryption-key.age }} }}
    identityFile:      {{ fileReference: {{ volume: {{ secret: {{ secretName: klio-age-identity }} }},        path: identity.txt }} }}
  tier2:
    cache:
      pvcTemplate: {{ accessModes: [ReadWriteOnce], resources: {{ requests: {{ storage: 2Gi }} }} }}
    encryptionKeyFile: {{ fileReference: {{ volume: {{ secret: {{ secretName: klio-encryption-key-age }} }}, path: encryption-key.age }} }}
    identityFile:      {{ fileReference: {{ volume: {{ secret: {{ secretName: klio-age-identity }} }},        path: identity.txt }} }}
    s3:
      prefix: klio
      bucketName: klio-bucket
      endpoint: https://rustfs.default.svc:9000
      region: us-east-1
      accessKeyId:     {{ name: rustfs-secret, key: RUSTFS_ACCESS_KEY }}
      secretAccessKey: {{ name: rustfs-secret, key: RUSTFS_SECRET_KEY }}
      customCaBundle:  {{ name: rustfs-tls,    key: tls.crt }}
  template:
    spec:
      containers:
        - name: server                              # the operator's container, customised here only through scheduling
          ports: [{{ name: metrics, containerPort: 9464 }}]
      tolerations:
        - {{ key: node-role.kubernetes.io/klio, operator: Exists, effect: NoSchedule }}
      affinity:
        nodeAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
            nodeSelectorTerms:
              - matchExpressions:
                  - {{ key: workload, operator: In, values: [klio] }}
EOF

until kubectl -n klio get pod -l klio.cnpg.io/klio-server=klio-server -o name | grep -q .; do sleep 2; done
kubectl -n klio wait --for=condition=Ready pod -l klio.cnpg.io/klio-server=klio-server --timeout=300s
kubectl -n klio get pods -o wide"""},
                {"id": "8.5", "title": "Two identical databases: one with Klio, one with Barman", "what": "two Clusters: PluginConfiguration klio and barman", "done": lambda s: healthy("pg-klio")(s) and healthy("pg-barman")(s),
                 "why": "To compare fairly we need the same cluster twice. <code>pg-klio</code> points its plugin at the Klio server through a "
                        "<code>PluginConfiguration</code>. <code>pg-barman</code> uses the Barman Cloud plugin and the ObjectStore from before. "
                        "The <code>pg_hba</code> line lets the Klio sidecar open a local replication connection.",
                 "cmd": """kubectl apply -f - <<'EOF'
apiVersion: klio.cnpg.io/v1alpha1
kind: PluginConfiguration
metadata: { name: klio-plugin-config }
spec:
  serverAddress: klio-server.klio          # <service>.<namespace>: the server lives in another namespace
  clientSecretName: pg-klio-klio-user
  serverSecretName: klio-server-tls
  clusterName: pg-klio
  tier1:
    retention: { keepLatest: 5 }
  tier2:
    enableBackup: true
    retention: { keepLatest: 10 }
---
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata: { name: pg-klio }
spec:
  instances: 1
  imageCatalogRef: { apiGroup: postgresql.cnpg.io, kind: ClusterImageCatalog, name: postgresql, major: @PG_KLIO_MAJOR@ }
  postgresql:
    parameters: { checkpoint_timeout: 30s }       # short, so a base backup does not idle for minutes waiting for a checkpoint
    pg_hba:
      - local replication all peer map=local      # lets Klio stream WAL locally; WAL is streamed, not archived
  plugins:
    - name: klio.cnpg.io
      enabled: true
      parameters: { pluginConfigurationRef: klio-plugin-config }
  bootstrap:
    initdb: { database: app, owner: app }
  affinity:
    nodeSelector: { workload: postgres }
  storage: { size: 2Gi }
---
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata: { name: pg-barman }
spec:
  instances: 1
  imageCatalogRef: { apiGroup: postgresql.cnpg.io, kind: ClusterImageCatalog, name: postgresql, major: @PG_KLIO_MAJOR@ }
  postgresql:
    parameters: { checkpoint_timeout: 30s }       # short, so a base backup does not idle for minutes waiting for a checkpoint
  plugins:
    - name: barman-cloud.cloudnative-pg.io
      isWALArchiver: true                          # WAL goes out through archive_command, one 16 MB segment at a time
      parameters: { barmanObjectName: barman-store }
  bootstrap:
    initdb: { database: app, owner: app }
  affinity:
    nodeSelector: { workload: postgres }
  storage: { size: 2Gi }
EOF

kubectl wait --for=condition=Ready cluster/pg-klio cluster/pg-barman --timeout=420s
kubectl get cluster"""},
                {"id": "8.6", "title": "Load the same data into both", "what": "INSERT the same rows into pg-klio and pg-barman", "done": lambda s: rows_at_least("pg-klio", 300000)(s) and rows_at_least("pg-barman", 300000)(s),
                 "why": "300 000 rows each. <code>VACUUM FREEZE</code> and a checkpoint give both a quiet, comparable starting point: "
                        "without it, hint-bit rewrites dirty every page and no deduplication scheme can look good.",
                 "cmd": """for c in pg-klio pg-barman; do
  echo "== $c"
  kubectl cnpg psql $c -- -d app -qAt \\
    -c "CREATE TABLE IF NOT EXISTS events(id bigserial PRIMARY KEY, ts timestamptz DEFAULT now(), src text, payload text)" \\
    -c "GRANT ALL ON events, events_id_seq TO app" \\
    -c "INSERT INTO events(src, payload) SELECT 'seed', md5(random()::text) || md5(random()::text) FROM generate_series(1, 300000)" \\
    -c "VACUUM (FREEZE, ANALYZE) events" \\
    -c "CHECKPOINT" \\
    -c "SELECT count(*) || ' rows, ' || pg_size_pretty(pg_database_size('app'))"
done"""},
                {"id": "8.7", "title": "How does each one move WAL?", "what": "pg_stat_replication of the primary, files in each store",
                 "why": "Klio holds a <i>replication slot</i> on the primary and streams WAL continuously: the server is a replica of sorts. "
                        "Barman ships a WAL file only once it is complete (16 MB, or after <code>archive_timeout</code>).",
                 "cmd": """echo "== pg-klio: Klio is a streaming client (application_name = klio)"
kubectl cnpg psql pg-klio -- -d app \\
  -c "select application_name, state, sync_state from pg_stat_replication where application_name = 'klio'" \\
  -c "select slot_name, active from pg_replication_slots"

echo "== pg-barman: archive_command ships completed segments"
kubectl cnpg psql pg-barman -- -d app -c "select archived_count, last_archived_wal, last_archived_time from pg_stat_archiver" """},
                {"id": "8.8", "title": "The first base backup, side by side", "what": "Backup resources with the klio and barman plugins", "done": lambda s: backup_done("pg-klio", "klio")(s) and backup_done("pg-barman", "barman")(s),
                 "why": "Two <code>Backup</code> objects, identical but for the plugin. The first backup of anything is the least interesting number: "
                        "everything has to be copied once.",
                 "cmd": """backup() {  # backup <cluster> <plugin> <name>
  kubectl apply -f - <<EOF
apiVersion: postgresql.cnpg.io/v1
kind: Backup
metadata: { name: $3, labels: { cnpg.io/cluster: $1 } }
spec: { method: plugin, target: primary, cluster: { name: $1 }, pluginConfiguration: { name: $2 } }
EOF
  kubectl wait --for=jsonpath='{.status.phase}'=completed backup/$3 --timeout=900s
}

t0=$(date +%s); backup pg-klio   klio.cnpg.io                   pg-klio-bk1;   echo "Klio:   $(( $(date +%s) - t0 ))s"
t0=$(date +%s); backup pg-barman barman-cloud.cloudnative-pg.io pg-barman-bk1; echo "Barman: $(( $(date +%s) - t0 ))s"
kubectl get backup"""},
                {"id": "8.9", "title": "Growth: what does the next backup cost?", "what": "du of the Klio volume and the Barman bucket after a second backup",
                 "why": "Append about 5% of new rows to each, back up again, twice. The interesting number is the <i>growth per additional backup</i>: "
                        "Klio deduplicates, so it stores only what changed. Barman uploads a full compressed copy every time.",
                 "cmd": """klio_kb()   { kubectl -n klio exec $(kubectl -n klio get pod -l klio.cnpg.io/klio-server=klio-server -o name) -- du -sk /data/base | cut -f1; }
barman_kb() { kubectl exec -n default deploy/rustfs -c rustfs -- du -sk /data/barman-bucket/pg-barman/base | cut -f1; }
backup() {
  kubectl apply -f - <<EOF
apiVersion: postgresql.cnpg.io/v1
kind: Backup
metadata: { name: $3, labels: { cnpg.io/cluster: $1 } }
spec: { method: plugin, target: primary, cluster: { name: $1 }, pluginConfiguration: { name: $2 } }
EOF
  kubectl wait --for=jsonpath='{.status.phase}'=completed backup/$3 --timeout=900s >/dev/null
}
TS=$(date +%H%M%S)
echo "after backup 1:  Klio base $(klio_kb) KiB   Barman base $(barman_kb) KiB"
for n in 2 3; do
  for c in pg-klio pg-barman; do
    kubectl cnpg psql $c -- -d app -qAt -c "INSERT INTO events(src, payload) SELECT 'append', md5(random()::text) || md5(random()::text) FROM generate_series(1, 15000)" -c "CHECKPOINT" >/dev/null
  done
  k0=$(klio_kb); b0=$(barman_kb)
  backup pg-klio   klio.cnpg.io                   pg-klio-bk$n-$TS
  backup pg-barman barman-cloud.cloudnative-pg.io pg-barman-bk$n-$TS
  sleep 5
  echo "after backup $n:  Klio base $(klio_kb) KiB (+$(( $(klio_kb) - k0 )))   Barman base $(barman_kb) KiB (+$(( $(barman_kb) - b0 )))"
done""",
                 "note": "Klio keeps its backups in Tier 1 and copies them to S3 later. The numbers differ because Klio stores uncompressed, deduplicated blocks."},
                {"id": "8.10", "title": "Point-in-time recovery with Klio", "what": "Cluster with recoveryTarget from the Klio server",
                 "why": "Same story as the Barman recovery, with the plugin swapped. Note the time, delete everything, then ask Klio for a new cluster as of that moment. "
                        "The restore uses its own <code>PluginConfiguration</code> pointing at the origin's identity.",
                 "cmd": f"""T=$(kubectl cnpg psql pg-klio -- -d app -Atc "select to_char(clock_timestamp() at time zone 'UTC', 'YYYY-MM-DD HH24:MI:SS.US') || '+00'")
N=$(kubectl cnpg psql pg-klio -- -d app -Atc "select count(*) from events")
echo "T=$T  rows=$N"; sleep 3

echo "OOPS"; kubectl cnpg psql pg-klio -- -d app -qAt -c "DELETE FROM events" -c "SELECT pg_switch_wal()" >/dev/null
sleep 6

kubectl apply -f - <<EOF
{KLIO_RESTORE_CFG}
---
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata: {{ name: pg-klio-pitr }}
spec:
  instances: 1
  imageCatalogRef: {{ apiGroup: postgresql.cnpg.io, kind: ClusterImageCatalog, name: postgresql, major: @PG_KLIO_MAJOR@ }}
  storage: {{ size: 2Gi }}
  affinity:
    nodeSelector: {{ workload: postgres }}
  bootstrap:
    recovery:
      source: origin
      database: app
      owner: app
      recoveryTarget: {{ targetTime: "$T" }}
  externalClusters:
    - name: origin
      plugin:
        name: klio.cnpg.io
        parameters: {{ pluginConfigurationRef: klio-restore-config }}
EOF
kubectl wait --for=condition=Ready cluster/pg-klio-pitr --timeout=600s
echo "expected $N rows; Klio restored: $(kubectl cnpg psql pg-klio-pitr -- -d app -Atc 'select count(*) from events')"
"""},
                {"id": "8.11", "title": "Clean up and put the data back", "what": "kubectl delete cluster pg-klio-pitr, re-seed if needed",
                 "why": "Look around in <code>pg-klio-pitr</code> first if you like (the SQL Console reaches it too). Then remove it, and re-insert the rows "
                        "the OOPS deleted from <code>pg-klio</code>: the next step needs them.",
                 "cmd": """N=$(kubectl cnpg psql pg-klio-pitr -- -d app -Atc "select count(*) from events" 2>/dev/null || echo 0)
[ "${N:-0}" -gt 0 ] || N=360000                    # never reseed an empty table: 8.12 and 8.14 are about the data coming back
kubectl delete cluster pg-klio-pitr

echo "putting $N rows back into pg-klio for the next step"
kubectl cnpg psql pg-klio -- -d app -qAt -c "INSERT INTO events(src, payload) SELECT 'reseed', md5(random()::text) FROM generate_series(1, $N)" >/dev/null
kubectl cnpg psql pg-klio -- -d app -Atc "select count(*) from events" """},
                {"id": "8.12", "title": "Disaster: who loses the last seconds?", "what": "stop the primaries and count the rows each store can recover", "danger": True,
                 "why": "Let both WAL pipelines drain, write one last burst of 1 000 rows with no WAL switch afterwards, then destroy both clusters, pods and volumes, instantly. "
                        "Recover each from its own backup system. Klio streamed the burst as it was written. Barman is still waiting for the segment to fill up.",
                 "cmd": f"""drain() {{ seg=$(kubectl cnpg psql $1 -- -d app -Atc "select pg_walfile_name(pg_switch_wal())"); sleep 12; echo "$1: WAL up to $seg shipped"; }}
drain pg-klio; drain pg-barman

for c in pg-klio pg-barman; do
  kubectl cnpg psql $c -- -d app -qAt -c "INSERT INTO events(src, payload) SELECT 'last-burst', md5(random()::text) FROM generate_series(1, 1000)" >/dev/null
done
N_klio=$(kubectl cnpg psql pg-klio -- -d app -Atc 'select count(*) from events')
N_barman=$(kubectl cnpg psql pg-barman -- -d app -Atc 'select count(*) from events')
echo "committed rows: pg-klio $N_klio, pg-barman $N_barman"
sleep 2

echo "DISASTER"
for c in pg-klio pg-barman; do
  kubectl delete cluster $c --wait=false --force --grace-period=0 >/dev/null 2>&1
  kubectl delete pod,pvc -l cnpg.io/cluster=$c --force --grace-period=0 --wait=false >/dev/null 2>&1
done
sleep 5

kubectl apply -f - <<EOF
{KLIO_RESTORE_CFG}
---
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata: {{ name: pg-klio-restored }}
spec:
  instances: 1
  imageCatalogRef: {{ apiGroup: postgresql.cnpg.io, kind: ClusterImageCatalog, name: postgresql, major: @PG_KLIO_MAJOR@ }}
  storage: {{ size: 2Gi }}
  affinity: {{ nodeSelector: {{ workload: postgres }} }}
  bootstrap: {{ recovery: {{ source: origin, database: app, owner: app }} }}
  externalClusters:
    - name: origin
      plugin: {{ name: klio.cnpg.io, parameters: {{ pluginConfigurationRef: klio-restore-config }} }}
---
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata: {{ name: pg-barman-restored }}
spec:
  instances: 1
  imageCatalogRef: {{ apiGroup: postgresql.cnpg.io, kind: ClusterImageCatalog, name: postgresql, major: @PG_KLIO_MAJOR@ }}
  storage: {{ size: 2Gi }}
  affinity: {{ nodeSelector: {{ workload: postgres }} }}
  bootstrap: {{ recovery: {{ source: origin, database: app, owner: app }} }}
  externalClusters:
    - name: origin
      plugin: {{ name: barman-cloud.cloudnative-pg.io, parameters: {{ barmanObjectName: barman-store, serverName: pg-barman }} }}
EOF
kubectl wait --for=condition=Ready cluster/pg-klio-restored cluster/pg-barman-restored --timeout=900s

for c in klio barman; do
  if [ $c = klio ]; then want=$N_klio; else want=$N_barman; fi
  got=$(kubectl cnpg psql pg-$c-restored -- -d app -Atc "select count(*) from events")
  echo "$c: recovered $got of $want rows, lost $(( want - got ))"
done""",
                 "note": "Klio's recovery point is the last streamed WAL byte. Barman's is the last <i>completed</i> segment. That difference is the RPO."},
                {"id": "8.13", "title": "Worse: lose the Klio server too", "what": "delete the Klio server and its volume, then recover", "danger": True,
                 "why": "Tier 2 is an <i>asynchronous</i> copy of Tier 1 in S3. Wait until it has caught up, then delete the Klio server and its volumes. "
                        "Tier 1 is gone. Everything that is left is in the bucket, encrypted.",
                 "cmd": """for i in $(seq 1 30); do
  t1=$(kubectl -n klio exec $(kubectl -n klio get pod -l klio.cnpg.io/klio-server=klio-server -o name) -- du -sk /data | cut -f1)
  t2=$(kubectl exec -n default deploy/rustfs -c rustfs -- du -sk /data/klio-bucket | cut -f1)
  echo "Tier 1 $t1 KiB   Tier 2 (S3) $t2 KiB"
  [ $(( (t1 - t2) * 100 / t1 )) -lt 2 ] && [ $(( (t2 - t1) * 100 / t1 )) -lt 2 ] && break; sleep 10
done
sleep 20

echo "DISASTER: Klio server and volumes deleted"
kubectl -n klio delete server klio-server --wait=true
kubectl -n klio delete pvc -l klio.cnpg.io/klio-server=klio-server --wait=true
kubectl -n klio get pvc""",
                },
                {"id": "8.14", "title": "Recover from Tier 2 with a read-only DR server", "what": "read-only Server (DR mode) on Tier 2, then a recovery cluster",
                 "why": "A new server in <code>read-only</code> mode that reads only Tier 2 (<code>enableRecovery</code>). Then a normal recovery cluster "
                        "that points at it. The data comes back from S3, decrypted with the Age key.",
                 "cmd": f"""kubectl apply -f - <<'EOF'
apiVersion: cert-manager.io/v1
kind: Certificate
metadata: {{ name: klio-dr-tls, namespace: klio }}
spec:
  secretName: klio-dr-tls
  commonName: klio-dr
  dnsNames: [klio-dr, klio-dr.klio, klio-dr.klio.svc, klio-dr.klio.svc.cluster.local]
  usages: [server auth]
  issuerRef: {{ name: klio-selfsigned, kind: ClusterIssuer, group: cert-manager.io }}
---
apiVersion: klio.cnpg.io/v1alpha1
kind: Server
metadata: {{ name: klio-dr, namespace: klio }}
spec:
  mode: read-only
  image: ghcr.io/cloudnative-pg/klio:v{KLIO}
  imagePullPolicy: IfNotPresent
  tlsSecretName: klio-dr-tls
  caSecretName: klio-server-ca
  tier2:
    cache:
      pvcTemplate: {{ accessModes: [ReadWriteOnce], resources: {{ requests: {{ storage: 2Gi }} }} }}
    encryptionKeyFile: {{ fileReference: {{ volume: {{ secret: {{ secretName: klio-encryption-key-age }} }}, path: encryption-key.age }} }}
    identityFile:      {{ fileReference: {{ volume: {{ secret: {{ secretName: klio-age-identity }} }},        path: identity.txt }} }}
    s3:
      prefix: klio
      bucketName: klio-bucket
      endpoint: https://rustfs.default.svc:9000
      region: us-east-1
      accessKeyId:     {{ name: rustfs-secret, key: RUSTFS_ACCESS_KEY }}
      secretAccessKey: {{ name: rustfs-secret, key: RUSTFS_SECRET_KEY }}
      customCaBundle:  {{ name: rustfs-tls,    key: tls.crt }}
  template:
    spec:
      containers:
        - name: server                              # the operator's container, customised here only through scheduling
          ports: [{{ name: metrics, containerPort: 9464 }}]
      tolerations:
        - {{ key: node-role.kubernetes.io/klio, operator: Exists, effect: NoSchedule }}
      affinity:
        nodeAffinity:
          requiredDuringSchedulingIgnoredDuringExecution:
            nodeSelectorTerms:
              - matchExpressions:
                  - {{ key: workload, operator: In, values: [klio] }}
EOF
kubectl -n klio wait --for=condition=Ready certificate/klio-dr-tls --timeout=120s
kubectl get secret klio-dr-tls -n klio -o yaml | grep -vE '^\\s+(uid|resourceVersion|creationTimestamp|namespace):' | kubectl apply -n demo -f -
until kubectl -n klio get pod -l klio.cnpg.io/klio-server=klio-dr -o name | grep -q .; do sleep 2; done
kubectl -n klio wait --for=condition=Ready pod -l klio.cnpg.io/klio-server=klio-dr --timeout=300s

kubectl apply -f - <<'EOF'
apiVersion: klio.cnpg.io/v1alpha1
kind: PluginConfiguration
metadata: {{ name: klio-dr-restore-config }}
spec:
  serverAddress: klio-dr.klio
  clientSecretName: pg-klio-klio-user
  serverSecretName: klio-dr-tls
  clusterName: pg-klio
  mode: read-only
  tier2:
    enableRecovery: true
---
apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata: {{ name: pg-klio-tier2 }}
spec:
  instances: 1
  imageCatalogRef: {{ apiGroup: postgresql.cnpg.io, kind: ClusterImageCatalog, name: postgresql, major: @PG_KLIO_MAJOR@ }}
  storage: {{ size: 2Gi }}
  affinity: {{ nodeSelector: {{ workload: postgres }} }}
  bootstrap: {{ recovery: {{ source: origin, database: app, owner: app }} }}
  externalClusters:
    - name: origin
      plugin: {{ name: klio.cnpg.io, parameters: {{ pluginConfigurationRef: klio-dr-restore-config }} }}
EOF
kubectl wait --for=condition=Ready cluster/pg-klio-tier2 --timeout=900s
echo "recovered from Tier 2: $(kubectl cnpg psql pg-klio-tier2 -- -d app -Atc 'select count(*) from events') rows" """,
                 "note": "Tier 2 holds completed WAL files, so its recovery point is coarser than Tier 1's continuous stream. That is the price of an offsite copy."},
            ],
        },
    ]
