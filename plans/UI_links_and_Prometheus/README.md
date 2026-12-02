# Plan: Links to the UIs and Prometheus (idea 7, the part not covered by the other plans)

**Maturity: Medium for the RustFS console link (built); Low for Prometheus and Grafana (deferred).** Built unattended with `/get-lucky` on 2026-12-02 on Stephen's explicit request. Evidence: `COMMENTS.md` #15, #17. Work package: `Implementation plan.md`, WP10.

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
