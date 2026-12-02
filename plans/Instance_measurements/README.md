# Plan: Measurements on the graph: CPU, backends, disk badge, machine chips (idea 7 machine stats, idea 13 phase 2)

**Maturity: Medium (built unattended with `/get-lucky` on 2026-12-02, at maturity Low, on Stephen's explicit request).** Evidence: `COMMENTS.md` #18, Part 5 (the modern demo's CPU module and size badge). Work package: `Implementation plan.md`, WP4. Assessment: inline (the design was taken from a measured reference and the plan); no three-agent review.

## Decisions (answered by the run, 2026-12-02)

| Question | Decision | Confidence | Why |
| :-- | :-- | :-- | :-- |
| CPU source | The kubelet stats summary per node through the existing `kubectl proxy`, sampled every 5 s by its own thread, millicores from the counter delta over the kubelet's own timestamps | high | No metrics-server, nothing runs in a pod; the modern demo measured about 33 ms for 6 pods |
| Where the pure parts live | New `app/kube_stats.py` (stdlib), cases in `app/check.py` | high | `server.py` starts threads at import, `check.py` must not |
| Disk badge | Primary's `app` database size over its volume request, one decimal, green below 70, gold from 70, coral from 85; tooltip says WAL and other databases are not counted | med | `size` was already in the probe; a lower bound is better than no figure |
| Backends | `count(*)` of client backends added to the probe SQL, shown on the primary's box | med | One query already runs every 2.5 s |
| Machine strip | Two chips in the Platform strip: laptop load of N CPUs, and the Docker VM's CPUs and memory plus what the nodes use | med | Answers "will it fit on my laptop" |

## Alternatives rejected

- Prometheus or metrics-server: a new component (idea 7, deferred).
- `kubectl exec` into each pod for cgroup files: a process per pod per poll (the modern demo measured 43 ms each).
- A disk guard that pauses writes: needs a workload that can be paused; not copied (out of scope in the plan).

## Line items (all built, one commit)

1. `app/kube_stats.py` and its cases in `app/check.py` (quantities, percentage, first sample, restart, new pod, clock back, same stamp keeps the figure, the summary parser).
2. `app/server.py`: `cpu_sampler`, `read_docker`, `machine()`, `cpu` on each instance pod, `conns` and `disk` on each cluster.
3. `app/static/live.js`: `cpu 71m` and `N backends` in the instance box, the disk badge on the cluster frame, the two chips; `app/tests/render_check.js`: two scenarios.
4. README and `app/CLAUDE.md`.

## Verification

- `check.py`, `py_compile`, `node --check`, the render check (17 scenarios).
- Live, 2026-12-02: after a restart `/api/state` carried `cpu` for the instances (primary 32 m with the writer running), `disk` 2.0 and `conns` 1 for both clusters, and `machine` (18 CPUs, Docker VM 18 CPUs and 16.8 GB, nodes using 233 m and 2.4 GB on 3 nodes). `/api/state` stayed at about 1 ms.
- **Cross-check of the CPU figure:** the primary's cgroup `usage_usec` over 20 s gave 30 m for the whole pod; the page figure for the postgres container was 29 m.
- NOT run: the page in a browser (text placement in the box and the badge on the frame are geometry from the code), CPU after a pod restart on a live cluster (only the rule is tested, with a synthetic sample).
