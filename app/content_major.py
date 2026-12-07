"""Steps 7.3 to 7.6: the major upgrade, done next to the running cluster. See content.py for the conventions.

Postgres @PG_FROM_MAJOR@ keeps running while a new Postgres @PG_TO_MAJOR@ cluster is built from it and fed by logical replication. The application only moves
when the user runs the switch step (that is the approval), and the old cluster only goes away after that.
"""
from content import cl, healthy, PGIMG, SETTLE

OLD, NEW = "pg-main", "pg-main-19"
SETTLE_NEW = SETTLE.replace(OLD, NEW)     # the same wait for the operator to converge, on the new cluster


def _app_on_new(s):
    return (s.get("app") or {}).get("host") == NEW + "-rw"


def _replicating(s):
    return any(x["to"] == NEW and x["applied"] for x in s.get("logical", []))


PUBLICATION = """apiVersion: postgresql.cnpg.io/v1
kind: Publication
metadata: { name: pg-main-upgrade }
spec:
  cluster: { name: pg-main }
  name: upgrade
  dbname: app
  target: { allTables: true }               # every table of the database app
  publicationReclaimPolicy: delete          # deleting this object drops the publication again"""

SUBSCRIPTION = """apiVersion: postgresql.cnpg.io/v1
kind: Subscription
metadata: { name: pg-main-19-upgrade }
spec:
  cluster: { name: pg-main-19 }             # the subscriber: the new cluster
  name: upgrade
  dbname: app
  publicationName: upgrade
  externalClusterName: pg-main              # where the publication lives (see externalClusters of the new cluster)
  subscriptionReclaimPolicy: delete         # deleting this object drops the subscription (and its slot on the old cluster) again"""

NEW_CLUSTER = """apiVersion: postgresql.cnpg.io/v1
kind: Cluster
metadata: { name: pg-main-19 }
spec:
  instances: 3
  imageCatalogRef: { apiGroup: postgresql.cnpg.io, kind: ClusterImageCatalog, name: postgresql, major: @PG_TO_MAJOR@ }   # the only real difference
  imagePullPolicy: IfNotPresent
  enableSuperuserAccess: true
  superuserSecret: { name: pg-main-superuser }   # the same logins as pg-main: the application keeps its password
  replicationSlots: { highAvailability: { enabled: true } }
  primaryUpdateMethod: switchover
  postgresql:
    parameters:
      pg_stat_statements.max: "10000"
      pg_stat_statements.track: all
      checkpoint_timeout: 30s
    synchronous: { method: any, number: 1, dataDurability: required }
  bootstrap:
    initdb:
      database: app
      owner: app
      secret: { name: pg-main-app }
      import:                                    # copy the structure of the database app from pg-main (no rows: replication brings those)
        type: microservice
        schemaOnly: true
        databases: [app]
        source: { externalCluster: pg-main }
  externalClusters:
  - name: pg-main
    connectionParameters: { host: pg-main-rw, user: postgres, dbname: app }   # dbname app: the subscription replicates this database
    password: { name: pg-main-superuser, key: password }
  storage: { size: 1Gi }
  resources:
    requests: { cpu: 100m, memory: 256Mi }
    limits:   { memory: 1Gi }
  affinity:
    nodeSelector: { workload: postgres }
  plugins:
  - name: barman-cloud.cloudnative-pg.io
    isWALArchiver: true
    parameters: { barmanObjectName: barman-store }"""


def steps():
    return [
        {"id": "7.3", "title": "Major upgrade, part 1: build a Postgres @PG_TO_MAJOR@ cluster next to the @PG_FROM_MAJOR@ one", "what": "Publication on pg-main, new Cluster pg-main-19 bootstrapped with import",
         "done": healthy(NEW),
         "why": "<code>pg_upgrade</code> in place would take <code>pg-main</code> offline and leave no way back. Instead the old cluster keeps running and a <b>second cluster</b> is built beside it. "
                "First a <code>Publication</code> on <code>pg-main</code> says which tables will be replicated. Then <code>pg-main-19</code> is created with "
                "<code>bootstrap.initdb.import</code>: it connects to <code>pg-main</code>, copies the structure of the database <code>app</code>, and starts on Postgres @PG_TO_MAJOR@. "
                "It has the same logins as <code>pg-main</code>, and WAL archiving to S3 from its first second. The application still writes to the old cluster.",
         "cmd": "kubectl apply -f - <<'EOF'\n" + PUBLICATION + "\nEOF\n\nkubectl apply -f - <<'EOF'\n" + NEW_CLUSTER + "\nEOF\n\n"
                "kubectl wait --for=condition=Ready cluster/pg-main-19 --timeout=420s\n" + SETTLE_NEW + "\n\n"
                "kubectl cnpg psql pg-main-19 -- -d app -Atc \"select version()\" -c \"select count(*) || ' rows in events: only the structure is there so far' from events\"\n"
                "kubectl get cluster",
         "note": "Two clusters now show in the <b>Live cluster</b> panel. Nothing is replicated yet and nothing has moved."},
        {"id": "7.4", "title": "Major upgrade, part 2: replicate the data to @PG_TO_MAJOR@ while the application keeps writing", "what": "Subscription on pg-main-19, then compare row counts of both clusters",
         "done": _replicating,
         "why": "A <code>Subscription</code> on the new cluster connects to the publication on the old one. It first copies the existing rows, then follows every change as it happens (<b>logical replication</b>). "
                "That works across major versions, which physical replication cannot. In the <b>Live cluster</b> panel a line in its own color now runs from the old cluster to the new one. "
                "The writer is still on the old cluster: run the comparison twice and watch the new cluster keep up.",
         "cmd": "kubectl apply -f - <<'EOF'\n" + SUBSCRIPTION + "\nEOF\n\n"
                "until [ \"$(kubectl cnpg psql pg-main-19 -- -d app -Atc \"select count(*) from pg_subscription_rel where srsubstate <> 'r'\" 2>/dev/null)\" = 0 ] \\\n"
                "  && [ \"$(kubectl cnpg psql pg-main-19 -- -d app -Atc \"select count(*) from pg_subscription_rel\" 2>/dev/null)\" -gt 0 ]; do sleep 2; done      # every table copied\n\n"
                "for i in 1 2; do\n"
                "  for c in pg-main pg-main-19; do echo -n \"$c: \"; kubectl cnpg psql $c -- -d app -Atc \"select count(*) || ' rows in events' from events\" 2>/dev/null; done\n"
                "  sleep 3\n"
                "done",
         "note": "The counts differ by a few rows at most, and only while a change is in flight. Rows written to the old cluster keep arriving. "
                 "Sequences (the <code>id</code> of the table events) are <b>not</b> replicated: the next step takes care of that."},
        {"id": "7.5", "title": "Major upgrade, part 3: approve and move the application to @PG_TO_MAJOR@", "what": "stop the writer, let 19 catch up, copy the sequences, point the writer at pg-main-19",
         "danger": True, "done": _app_on_new,
         "why": "This is the approval. Run it only when you are satisfied with <code>pg-main-19</code>. The order matters: stop the writes to the old cluster, wait until the new cluster has received "
                "everything the old one wrote (compare WAL positions), copy the sequence positions (replication does not carry them), then point the application at <code>pg-main-19-rw</code> and start it. "
                "No row is lost. The only cost is the pause while the writer is stopped. The old cluster stays untouched, as a way back, until the last step.",
         "cmd": "kubectl scale deploy/app-writer --replicas=0\nkubectl wait --for=delete pod -l app=app-writer --timeout=60s\n\n"
                "LSN=$(kubectl cnpg psql pg-main -- -d app -Atc \"select pg_current_wal_lsn()\" 2>/dev/null)\n"
                "until [ \"$(kubectl cnpg psql pg-main-19 -- -d app -Atc \"select coalesce(bool_and(received_lsn >= '$LSN'::pg_lsn), false) from pg_stat_subscription where subname = 'upgrade' and relid is null\" 2>/dev/null)\" = t ]; do sleep 1; done\n\n"
                "kubectl cnpg psql pg-main -- -d app -Atc \"select format('select setval(%L, %s);', schemaname || '.' || sequencename, last_value) from pg_sequences where last_value is not null\" 2>/dev/null \\\n"
                "  | kubectl cnpg psql pg-main-19 -- -d app -Atq 2>/dev/null\n\n"
                "for c in pg-main pg-main-19; do echo -n \"$c: \"; kubectl cnpg psql $c -- -d app -Atc \"select count(*) || ' rows in events, last id ' || (select last_value from events_id_seq) from events\" 2>/dev/null; done\n\n"
                "kubectl set env deploy/app-writer PGHOST=pg-main-19-rw\nkubectl scale deploy/app-writer --replicas=1\n"
                "kubectl rollout status deploy/app-writer --timeout=120s\nsleep 4; kubectl logs deploy/app-writer --tail=3",
         "note": "Look at the writer's last lines: <code>written on</code> now shows an IP of a <code>pg-main-19</code> pod, and the row count carries on from where the old cluster stopped. "
                 "The line in the <b>Live cluster</b> panel from the writer now ends at the new cluster. If the writer ran through the pooler from step 2.8, it now bypasses it: the pooler belongs to the old cluster."},
        {"id": "7.6", "title": "Major upgrade, part 4: stop the replication and tear down the @PG_FROM_MAJOR@ cluster", "what": "delete Subscription, Publication, pooler, scheduled backup and cluster pg-main",
         "danger": True, "done": lambda s: bool(cl(s, NEW) and not cl(s, OLD)),
         "why": "The application runs on <code>pg-main-19</code>, so the replication has done its job. Deleting the <code>Subscription</code> and the <code>Publication</code> removes them from both databases "
                "(and the replication slot, which would otherwise hold WAL on the old cluster). Then <code>pg-main</code> goes, with its pooler and its scheduled backup, which belonged to it. "
                "Last, the NodePort service that gave you <code>localhost:15432</code> is created again on the new cluster.",
         "cmd": "kubectl delete subscription pg-main-19-upgrade\nkubectl delete publication pg-main-upgrade\n\n"
                "kubectl delete scheduledbackup daily-backup --ignore-not-found\nkubectl delete pooler pooler-rw --ignore-not-found\n"
                "kubectl delete cluster pg-main\n\n"
                "kubectl patch cluster pg-main-19 --type merge -p \"$(cat <<'EOF'\nspec:\n  managed:\n    services:\n      additional:\n      - selectorType: rw\n        serviceTemplate:\n"
                "          metadata: { name: pg-main-rw-np }\n          spec:\n            type: NodePort\n            ports: [{ name: postgres, port: 5432, targetPort: 5432, nodePort: 30432 }]\nEOF\n)\"\n"
                "sleep 5\nkubectl get cluster,svc -l cnpg.io/cluster=pg-main-19",
         "note": "The backups of the old cluster stay in the bucket, under the name <code>pg-main</code>; <code>pg-main-19</code> archives under its own name, from its first second. "
                 "From here on the demo's cluster is <code>pg-main-19</code>."},
    ]
