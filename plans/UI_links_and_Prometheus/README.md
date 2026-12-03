# Plan: Links to the UIs and Prometheus (idea 7, the part not covered by the other plans)

**Maturity: Medium for the RustFS console link (built); Low for Prometheus and Grafana (deferred).** Built unattended with `/get-lucky` on 2026-12-02 on Stephen's explicit request. Evidence: `COMMENTS.md` #15, #17. Index entry: `Implementation plan.md`, WP10.

## Built: a console button for RustFS

| Question | Decision | Confidence | Why |
| :-- | :-- | :-- | :-- |
| Port-forward button or a permanent NodePort | A button: the server starts `kubectl port-forward -n default svc/rustfs 9001:9001 --address 127.0.0.1` | high | A NodePort needs the cluster re-created (`kind-config.yaml`) |
| What may the page ask for | `POST /api/forward` with a name from a fixed table (`FORWARDS`); nothing from the request goes into the command; same `X-Demo` and host checks as every POST | high | Rule 5 of `CLAUDE.md` (security) |
| Where does it open | `https://localhost:9001/rustfs/console/`: the service port 9001 serves TLS (cert-manager's CA) and the console lives under that path, the root answers an S3 `AccessDenied` | high (checked with curl on 2026-12-02) | |
| Cleanup | The process is a child of the UI server; `app/stop.sh` ends it (`pkill -P`), and the server stops it on exit | high (checked: after `app/stop.sh` nothing listened on 9001) | |

Verification: the render check (a button only while the pod is ready), live: `/api/forward` returned the URL, `curl -k` got HTTP 200 from the console page, an unknown name got 400 `unknown forward`, a POST without `X-Demo` got 403. NOT run: the page and the login in a browser; a busy port 9001 (the error path only reads the process output).

## Deferred: Prometheus, Grafana, a NodePort

- **Prometheus (one pod, scraping port 9187 of the instances, shown as a chip with arrows):** deferred. Rule 3 of `CLAUDE.md` asks for a written reason and Stephen's yes for a new component, and a run that may not ask questions cannot get the yes. Written reason, for when he decides: the demo says "in production a PodMonitor feeds Prometheus" in step 2.9 and shows no Prometheus; the image would have to be pre-loaded like `PG_IMAGES`; step 2.10 (appended, no renumbering) and `app/reset.sh` would need it.
- **Grafana and kube-prometheus-stack:** deferred with Prometheus (heavier, RAM not measured).
- **A NodePort for the console:** rejected for now (needs the cluster re-created).

## Prometheus, still open: the plan (from the earlier work package, 2026-12-02)

**Objective.** Show that metrics go somewhere: one Prometheus pod scraping the instances, a chip and arrows on the graph. Needs the developer's yes (rule 3).

**Context.** There is no Prometheus today (step 2.9 reads the exporter through the API proxy). Rule 3 requires a written reason and the developer's yes for a new dependency: here an in-cluster image, no new host tool (`helm` is already required). The image must be preloaded like `PG_IMAGES` so the demo does not pull during a talk.

**Out of scope.** Grafana and kube-prometheus-stack (a later decision); a NodePort (needs the cluster re-created); the Metrics tab tables.

**Verification, written first.**
- The step is blocked before the operator exists (`check.py` wiring) and `REQS` names it.
- `render_check.js`: Prometheus chip present when a pod of that kind exists; arrows from each instance.
- Live: Prometheus scrapes port 9187 of all instances (query `cnpg_collector_up` returns one series per instance).

**Line items.**
1. Written reason and the developer's yes in the commit message. Done when the message names both.
2. `config.env`, `app/content.py`, `00-provision.sh`: a `PROM_IMAGE` constant in the form `NAME="${NAME:-value}"` and the preload. Done when `python3 app/check.py` is green and the image is on the nodes.
3. A new step appended as 2.10 (no renumbering) that applies the manifest from `manifests/`; add it to `NEEDS`, `REQS` and `app/reset.sh`. Done when it runs and Reset removes it.
4. `server.py`, `live.js`: the pod kind, chip and arrows. Done when the render scenario passes.
5. A Prometheus entry in the `FORWARDS` table (the port-forward button built for RustFS). Done when the live check passes and no `kubectl port-forward` is left after `app/stop.sh`.
6. README: the new step and button; the metrics story in step 2.9's `note`. Done.

**Overall success.** Rule 3 is documented, not broken; Reset and deprovision leave nothing behind.
