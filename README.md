# CloudNativePG Studio

An interactive, GUI-driven demo of **CloudNativePG on Kubernetes**, running entirely on a local **kind** cluster. It covers installing the operator, deploying and scaling a cluster, backups to S3 with **Barman Cloud**, point-in-time recovery, failover, fencing, hibernation, minor and major upgrades, and the experimental **Klio** backup server.

It rebuilds an earlier script-driven demo (numbered shell scripts, no longer in this repository) as a walk-through. Every step shows the exact command, lets you edit it, and runs it. A **Live cluster** panel next to the steps shows the nodes, pods, replication, WAL archive, backups and Klio at every moment, so the audience sees what Kubernetes does about each command.

![The Cluster tab with the Live cluster panel](docs/screenshot.png)

```
./00-provision.sh      # kind + images + S3 + web UI (about 5 minutes the first time)
open http://localhost:8090
./99-deprovision.sh    # remove everything
```

## What you do

| Tab | Teaches | Features |
|---|---|---|
| 00 Intro | The story, the architecture, environment checks | **Reset the demo** |
| 01 Platform | Install the operator, the Barman Cloud plugin and an image catalog | `kubectl cnpg`, `ClusterImageCatalog`, CRDs |
| 02 Cluster | A 3-instance cluster from one manifest | replicas, quorum sync replication, the -rw/-ro/-r services, NodePort, scale out and in, PgBouncer `Pooler`, metrics, a writer application |
| 03 Extensions | PostGIS and TimescaleDB added to the Postgres pods without building an image | image volumes (`postgresql.extensions`), `extension_control_path`, the `Database` resource, a rolling update that mounts the extension images ([postgres-extensions-containers](https://github.com/cloudnative-pg/postgres-extensions-containers)). Runs on `pg-main`, which is PostgreSQL 18 for this reason (PostGIS 3.6.4 and TimescaleDB 2.31.0 are pinned to work with the 18.6 the demo starts on) |
| 04 Backup | WAL archive plus base backups in S3 | `ObjectStore`, `Backup`, `ScheduledBackup`, recoverability window |
| 05 Recovery | Restore and time travel | `bootstrap.recovery`, `recoveryTarget.targetTime` |
| 06 Availability | Break it and watch it heal | failover (pod and volume deleted), switchover, rolling restart, fencing, hibernation |
| 07 Upgrades | Three kinds of upgrade | minor update via the catalog, blue/green major upgrade 18 to 19 (after taking the extensions out: extension images are built per major): a new cluster, logical replication between the two, and a cutover you approve, operator upgrade |
| 08 Klio | A backup server instead of a bucket | Klio operator, mTLS, shared server on a reserved node, dedup growth, PITR, RPO comparison against Barman, Tier 2 recovery with a DR server |

The tab and step order follows the numbered scripts of that earlier demo (historical: the folder it lived in could not be found, so the mapping below cannot be checked against the scripts): install (01-05), status and data (06-07), backup (08-09), restore and PITR (12, 16-19), failover and scale (13-15), fencing and hibernation (30-33), upgrades (10-11, 41). Where a better way to show the same thing existed, it was used instead:

| Original script | Here |
|---|---|
| `00_provision.sh`, MinIO in a side container | `00-provision.sh`: kind with 3 PostgreSQL nodes plus 1 reserved for Klio, RustFS (S3 with TLS) inside the cluster |
| `01`-`04` plugin, operator, check, config files | tab 01, with the manifests visible in each step |
| `05`, `05b`, `06` cluster and status | tab 02: one cluster, `kubectl cnpg status`, a live writer instead of `app.sh` |
| `08`, `09`, `12`, `16`-`19` | tabs 04 and 05. PITR reads its target time from the data instead of a hand-edited `restore.yaml` |
| `13`-`15`, `30`-`33` | tabs 02 and 06 |
| `10`, `11`, `41` | tab 07 |
| (new, no original script) | tab 03: extensions as image volumes |
| `20`-`24` (13 to 14 via import), EPAS, `dashboard_install.sh`, Grafana and Loki | not rebuilt. The blue/green major upgrade (import plus logical replication) replaces the import path. EPAS needs EDB image pull credentials. Metrics are shown from the exporter in step 2.9 |
| the separate `../klio` scripts | tab 08, with the interesting parts of its acts 1 to 7 as steps |

## Architecture

```mermaid
flowchart LR
  B["Browser<br/>localhost:8090"] --> S["Studio server<br/>(Python, on the host)"]
  S -- "kubectl, kubectl proxy" --> K
  subgraph K["kind cluster: cnpg-demo"]
    direction LR
    OP["cnpg-system<br/>CloudNativePG operator<br/>Barman Cloud plugin<br/>Klio operator"]
    subgraph PGN["3 nodes (workload=postgres)"]
      PM["pg-main<br/>3 instances + Barman sidecar"]
      PK["pg-klio<br/>+ Klio sidecar"]
      PB["pg-barman<br/>+ Barman sidecar"]
    end
    subgraph KN["1 node (workload=klio, tainted)"]
      KS["Klio server<br/>tier 1: PVCs"]
    end
    S3[("RustFS S3 with TLS<br/>barman-bucket<br/>klio-bucket = tier 2")]
  end
  PM -- "WAL archive + base backups" --> S3
  PB -- "WAL archive + base backups" --> S3
  PK -- "WAL stream + base backups (mTLS)" --> KS
  KS -- "async copy" --> S3
```

* **The RustFS console** opens from the "console" button on the RustFS chip in the Live panel's Platform strip: the server starts `kubectl port-forward` to `svc/rustfs`, bound to `127.0.0.1` only, and the page opens `https://localhost:9001/rustfs/console/` (the browser warns once about the demo's own CA; login is `S3_USER` and `S3_PASSWORD` from `config.env`). `app/stop.sh` ends it. If every call in the console answers 403, the browser still holds a login from an earlier RustFS pod (or from another demo that used `localhost:9001`, such as one with MinIO): log out or clear the site data for `localhost:9001` and log in again. The button also refuses to start while something else already listens on that port.
* **The UI** is a small Python server (standard library only) with a static front end. It runs on your machine, not in a container, because it drives `kubectl`, `helm` and `kind`. It listens on `127.0.0.1` only and rejects requests that do not come from `localhost` with its own header, because it executes the commands you see.
* **The demo's kubeconfig** is private: `state/kubeconfig`, with `demo` as default namespace. Your own `~/.kube/config` is never touched. To use the same `kubectl` in a terminal: `export KUBECONFIG="$PWD/state/kubeconfig"`.
* **Nothing about progress is stored.** A step is marked *done* when the cluster says so (a cluster is healthy, a backup is completed). Steps without a derived state show *ran* after a successful run in the current page session.

### The UI

* **Steps**: each card has the command in an editable box, **Run**, **Stop** and **Reset**. Output streams in as it arrives, with exit code and duration. Edit the command, run it again.
* **Live cluster** (right, collapsible, **Expand** for full screen): cluster cards with phase, readiness, PostgreSQL version, current LSN, row count and recovery window. Below them the kind nodes with their pods: primary in gold, replicas in blue, not-ready pods pulsing orange, terminating pods in red, helper jobs dashed, volumes without a pod dashed. Animated lines show streaming replication (thicker when synchronous), WAL archive to S3 (turns red and thick during a base backup), the Klio stream and Tier 2 copy, restore reads, and application writes. A promoted replica flashes.
* **SQL Console** (top bar): `psql` on any live instance, primary or replica, any database. `\dt` and friends work. The equivalent `kubectl exec` is shown under the output.
* **Pills** in the top bar: kind, operator, Barman Cloud, Klio, cluster health.

## Prerequisites

* Docker (about 8 GB free for images, 6 GB RAM for the kind nodes), `kind`, `kubectl`, `helm`, `python3`, `openssl`; optional: `age` (`brew install age`), only for the Klio tab (without it provisioning skips the Klio key, warns, and step 8.1 stays blocked until you install `age` and run `./00-provision.sh` again)
* The `kubectl cnpg` plugin (step 1.2 shows how to install it)
* Internet access: GitHub (operator and plugin manifests, the RustFS sample), `ghcr.io` (PostgreSQL, Klio and plugin images), Docker Hub (`amazon/aws-cli`); tab 03 needs Kubernetes 1.33 or newer with image volumes (the kind node image of a current `kind` has them)
* Optional: `psql` on the host, to use the NodePort `localhost:15432` yourself (step 2.3 mentions it)

For development only: `node` (already needed for `node --check`) runs `node app/tests/render_check.js`, and `python3 app/check.py` needs nothing else.

Works natively on Apple Silicon and x86. No EDB subscription token is needed: this uses the community operator and images.

## Demo flow (about 50 minutes, plus waiting)

1. **Intro**: the story and the picture. Expand the Live cluster panel once so everybody knows what to look at.
2. **Platform** (5 min): install the operator and the plugin live. Show the CRDs.
3. **Cluster** (10 min): deploy `pg-main`, watch the primary and replicas appear. `kubectl cnpg status`. Load data and show the replicas hold the same rows. Start the writer. Scale to 4 and back to 3. Add a pooler.
4. **Extensions** (7 min): on `pg-main` (PostgreSQL 18), show that PostGIS is missing, add it as an image volume (a rolling update, the `+ postgis` line appears on each pod), create it with a `Database` resource and measure a distance. Then TimescaleDB: it also needs `shared_preload_libraries`, so Postgres restarts. Make a hypertable.
5. **Backup** (5 min): WAL archive, a backup (the red line in the panel), the bucket layout, the recovery window.
6. **Recovery** (8 min): restore into a new cluster, then the PITR story: two orders, a `DELETE` without `WHERE`, travel back.
7. **Availability** (8 min): kill the primary and its volume while the writer runs. Switchover, rolling restart, fence a replica, hibernate and wake.
8. **Upgrades** (8 min): minor update (tags flip one pod at a time), take the extensions out, then build a 19 cluster next to the 18 one, keep it in step with logical replication (violet line in the Live cluster), move the application on approval, and tear down the 18 cluster.
9. **Klio** (15 min, optional): install, certificates, server on the reserved node, two identical clusters, dedup growth, RPO comparison, Tier 2 recovery. Say that Klio is **experimental**.

Some steps are destructive on purpose and marked in red. Use **Reset the demo** on the Intro tab to start over (about 2 minutes), or `./99-deprovision.sh && ./00-provision.sh`.

## Files

```
00-provision.sh    kind, images, cert-manager, RustFS, Klio key, web UI
99-deprovision.sh  delete kind and stop the UI
config.env         versions, names, ports, demo credentials
kind-config.yaml   1 control plane, 3 postgres nodes, 1 tainted Klio node
manifests/         what provisioning applies (bucket creation job)
app/server.py      the server: runs commands, polls the cluster, SQL console
app/writer.py      parses the app-writer's counter line (pure; checked by app/check.py)
app/kube_stats.py  quantities, disk percentage, Kubernetes events and the demo start time (pure; checked by app/check.py)
app/content.py     tabs 1-4: the narrative and the command of every step
app/content_more.py  tabs 5-7
app/reset.sh       what the Reset button runs
app/check.py       checks that the step wiring is consistent (no cluster needed)
app/tests/         render_check.js: runs the Live graph in Node on recorded and built states (no browser)
app/static/        the front end (index.html, app.css, app.js, live.js)
state/, keys/      generated, git-ignored (kubeconfig, UI log, Age key pair)
```

## Credentials (local kind only)

| What | Value |
|---|---|
| S3 (RustFS) | `admin` / `admin` |
| PostgreSQL `app` user | generated by the operator, in secret `pg-main-app` (read it with `kubectl get secret pg-main-app -o jsonpath='{.data.password}' | base64 -d`) |
| PostgreSQL from the host | `localhost:15432` (NodePort 30432 of the first worker) |

## Troubleshooting

* **The UI says "kind cluster unreachable"**: `./00-provision.sh` creates `state/kubeconfig`. Re-run it, it is safe to repeat.
* **A restore waits and its job pod errors with "WAL not found"**: the base backup is only restorable once the WAL segment that ends it is archived. Steps 4.2 and 5.1 close the segment and wait for it. If you restore by hand right after a backup, do the same: `select pg_switch_wal()` and wait for `pg_stat_archiver`.
* **Backups from a replica take 5 minutes** on a quiet cluster: they wait for `archive_timeout`. The steps use `target: primary`.
* **Klio is experimental** (v0.0.20 here). It is pinned in `config.env`.
* The UI log is `state/ui.log`.
