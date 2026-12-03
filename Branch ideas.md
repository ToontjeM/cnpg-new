# Branch ideas: `stephen_get_lucky`

**Objective of this branch.** An experiment: Claude is given a list of improvement ideas for the CloudNativePG Studio demo (a vibe-coded repo by Ton, reviewed by the developer) and runs freely over them, to learn how much effort it takes to iterate from one idea to the next without spending much time, and how the work is best recorded in Git and on GitHub. Results: `Experiment summary.md` and `Experiment report.md`.

**Impact on the demo.** The demo gains the work of ideas 1 to 13 (the page follows the cluster, setup fails loudly, proof in the steps, versions in one place, a second title and colors on commands, status words and an events card in the Live graph, availability counts, Reset in the top bar, minimizable consoles). Part of it is already on `main` (up to `7ba1a07`), and `42bbcb1` on `main` removed the CPU, backends, machine chips and disk badge.

**Ideas attached.** Ideas 1 to 13 (built, in part or deferred), on purpose more than one: this branch is an experiment about running over a whole list. The rule of one idea per branch (see `CLAUDE.md`) applies from here on; ideas 14 to 22 and B1 to B3 are recorded here but need their own branches.

This file holds every comment, suggestion and idea raised on this branch, each with a maturity level and a scope (`General` or `Branch`, judged against the goal above). General ideas are also in `Ideas for improvement.md` on `main`; branch-only ideas (`B1` and up) stay here. The rules are in `CLAUDE.md` ("Workflow") and `docs/workflow.md`. `COMMENTS.md` is the history of comments #1 to #41 and is no longer updated; the `#N` numbers below point into it. How to build the ideas, merged into work packages: `Implementation plan.md`; the plan of each idea: `plans/<Idea_name>/README.md`. Sizes are my estimates, not measured: S under an hour, M a few hours, L a day or more. **verified** means read in the code or run on this machine on 2026-12-02; **not verified** says what is still open.

| # | Idea | Kind | Size | From comments | Needs a decision | Plan maturity | Scope |
| :-- | :-- | :-- | :-- | :-- | :-- | :-- | :-- |
| 1 | Make the page follow the cluster: visible age, ordered refreshes, a fresh snapshot after a run | Fix | S to M | #7 #10 #12 #13 #14 #19 #25 #27 | No | Medium, built (`1862a60`) | General (main idea, same number) |
| 2 | Quick fixes in the Live graph: Klio box state, arrow legend, progress during a long step | Fix | S | #28 #29 #25 | #29 | Medium, built (`9723244`, `ec11bdb`) | General (main idea, same number) |
| 3 | Setup that fails loudly: `age` optional, no inherited `KUBECONFIG`, `reset.sh` reports timeouts | Fix | S | #1 #3 #7 | No | Medium, built (`5ce5064`) | General (main idea, same number) |
| 4 | A step shows proof, not a claim: PITR check, one meaning for "done" | Fix | S | #21 #26 | No | Medium, built (`ec11bdb`) | General (main idea, same number) |
| 5 | Versions in one place (`config.env`) | Refactor | M | #8 #23 | No | Medium, built (`07f65aa`) | General (main idea, same number) |
| 6 | The step card: YAML and SQL in their own editor, colored commands, a second title | Feature | L | #4 #30 #31 #20 | Yes | Medium, stages 1 and 2 built (`0a72d54`), editor deferred | General (main idea, same number) |
| 7 | The Live graph shows more: ObjectStore chip, Prometheus, links to the UIs, machine stats | Feature | M to L | #9 #15 #17 #18 | Yes | Medium, built in part (`9723244`, `5a87b2b`, `3a316f6`), Prometheus and Grafana deferred | General (main idea, same number) |
| 8 | Availability tab shows failed writes and the real outage time | Feature | M | #22 | Yes | Medium, built (`92cb1cb`) | General (main idea, same number) |
| 9 | Reset button: top left, only when there is something to reset, a stronger confirm | Feature | S | #5 #6 | Yes | Medium, built (`e37701a`) | General (main idea, same number) |
| 10 | Bash console that does not block the screen | Feature | S to M | #2 | Yes | Medium, built (`e37701a`) | General (main idea, same number) |
| 11 | Start on PostgreSQL 17, upgrade to 18, and prove a new feature | Feature | L | #23 #24 | Yes | Low, deferred | General (main idea, same number) |
| 12 | Fix the dangling `../cnpg` reference in the docs | Docs | S | Part 5 of `COMMENTS.md` | Yes (which folder) | Medium, built (`92b41f2`) | General (main idea, same number) |
| 13 | Bring the modern demo's best graph ideas into the Live graph (writer states and numbers, disk badge, CPU, operator status words, events card) | Feature | M to L, in five phases | Part 5 of `COMMENTS.md`, #22 #18 #28 | Yes | Medium, phases 1 to 4 built (`9723244`, `5a87b2b`, `92cb1cb`, `cc46955`), phase 5 in part | General (main idea, same number) |
| 14 | Intro page (tab 00): make it obvious that the architecture picture is a scripted animation, and that the live version is in the demo | Fix | S | Stephen, 2026-12-03 | Yes (wording, whether to link the live graph) | Not started | General (main idea, same number) |
| 15 | The step's `kubectl apply` runs a YAML file, and an editor under the command box shows and edits that file | Feature | merged into 6 (the editor stage) | Stephen, 2026-12-03 | see 6 | Merged into 6 | General (main idea, same number) |
| 16 | Live graph layout, round 2: machine chips in a page footer; app-writer and pooler as pods; one vertical stack (clients, pooler, services rw, ro, r) | Feature | M | #32 #33 #34 | No | Not started | General (main idea, same number) |
| 17 | The object store shows the backups, and a restore shows that it reads the backups of `pg-main` from the same bucket | Feature | M | #35 #36 | No | Not started | General (main idea, same number) |
| 18 | A small AI helper in the Bash console that suggests commands to inspect the cluster | Feature | L | #37 | Yes (which option, new dependency, remote service, cost) | Not started | General (main idea, same number) |
| 19 | A "Workload" tab next to Kubernetes events: log of the writer and reader, with totals of retries, failures and time disconnected | Feature | M | #38 | Yes (retry in the writer, a reader pod) | Not started | General (main idea, same number) |
| 20 | Namespaces in the Live graph: the main cluster's namespace always framed, the others as small chips in the Platform frame that open on click, with minimize and hide icons | Feature | M to L | #39 | Yes | Not started | General (main idea, same number) |
| 21 | Expand gives the Live graph space instead of zooming it: nodes keep their size, the layout rearranges for the width, optional pop-out window | Feature | M to L | #40 | Yes | Not started | General (main idea, same number) |
| 22 | Reset in parts: a drop-down on Reset to go back to the start of a chosen tab (01 Platform ... 07 Klio) | Feature | M | #41 | Yes | Not started | General (main idea, same number) |
| 23 | A storyline document for the demo (`docs/storyline.md`) and a way to keep it true as ideas change the demo | Docs | M | Stephen, 2026-12-03 | Yes (who owns the story, how it is checked) | Low | General (main idea, same number) |
| 24 | Reusable best practices across demos: graphics, titles, naming, animation, layout, flow, performance, caching, interoperability, Git commits, registering comments and ideas | Docs | M to L | Stephen, 2026-12-03 | Yes (where shared practices live) | Low | General (main idea, same number) |
| B1 | Record in Git and on GitHub which ideas were built and what they mean: short subjects, trailers, one issue per idea, one pull request per run, a tag, a hook | Process | M | Stephen, 2026-12-03 | Yes | Low | Branch |
| B2 | A browser check run by Claude (or a short "look at this" list per idea) to cut the person's checking time | Process | M | Experiment report, section 9 | Yes | Not started | Branch |
| B3 | A control run on the slow path of `CLAUDE.md` (one idea at a time, questions answered first) to compare with the free run | Process | M | Experiment report, section 9 | Yes | Not started | Branch |

## Status after the `/get-lucky` run (2026-12-02, branch `stephen_get_lucky`)

Built unattended, at maturity Low, on Stephen's explicit request. The run itself merged nothing to `main`; on 2026-12-03 `main` received the run's commits up to `7ba1a07` and one more commit by Ton Machielsen (`42bbcb1`) that removed the CPU, backends, machine chips and disk badge (see "What happened on main" in `Experiment report.md`). What was verified and what was not is in each commit message and in `plans/<Idea_name>/README.md`.

- **Verified against a live cluster:** the state fields (`stores`, `writer`, `cpu`, `disk`, `conns`, `machine`, `events`, `leftovers`), steps 1.x, 2.1, 2.4, 2.5, 3.2, 4.3 to 4.5, 5.2, 5.3, 6.1, 6.2, the RustFS console forward, the cost of `/api/state` (about 1 ms, `?fresh=1` about 35 ms) and a CPU cross-check against the pod's cgroup.
- **Looked at in a headless Chrome screenshot (2026-12-02):** the Cluster tab: Reset button in the top bar, platform chips (ObjectStore, Laptop, Docker VM), disk badge, cpu and backends in the instance boxes, the writer text, the events section, the colored command view, the `what` line and the legends. One overlap was found and fixed (`2d2d107`).
- **Not exercised in a browser:** the Reset dialog, the console Minimize button, click-to-edit on a command, the console button on the RustFS chip, the amber and red header dot in real time (the headless run uses virtual time), steps 5.4, 6.4 and tab 7, and the four stale-page scenarios of idea 1. Whether the stale-page bug is fixed is **not known**: the root cause was never observed.
- **Deferred:** idea 11 (PostgreSQL 17 to 18: compatibility of the operator, the Barman plugin and Klio with 18 is untested; part 1, the versions in `config.env`, is built as idea 5), the YAML and SQL editor of idea 6, Prometheus and Grafana of idea 7 (a new component needs Stephen's yes), phase 5 of idea 13 (a Metrics tab).
- **Surprise worth reading:** on this laptop a switchover (step 5.3) left the writer without writes for 10.0 s (13 failed attempts) and a failover (step 5.2) for 6.9 s, one run each, cause not investigated (`plans/Availability_counts/README.md`).

Dependencies: 5 before 11. 6 is one change to the card in `app/static/app.js`, do not split it across branches. 7 shares the Platform strip and `build_state()`, build its four parts in one pass. 9 includes the gate (enable Reset only when there is something to reset), which is what makes a top-left button safe. Rule 3 of `CLAUDE.md` (no new dependency without a written reason and Stephen's yes) applies to 6 and 7.

---

## 1. Make the page follow the cluster

**Kind and size.** Fix, S to M. First in the list: the demo's main promise is that the graph shows what Kubernetes does.

**The problem.** The page (greyed steps, Live graph) stops following the cluster until something forces a refresh. Running any step, even a read-only one, makes it current. Eight reports: after Reset (1.3, 1.4), after 1.7 (2.1), the scale-out (2.6), the pooler arrow (2.8), the major upgrade (6.2), tab 7 (every Klio step), and twice "it waits for `cnpg status`".

**What is known (verified).** The server snapshot was fresh and correct each time I looked (every 1.5 s, answered in about 2 ms). The blocking rules and the drawing code are right (a headless run of `live.js` on the real state drew correctly). A run adds an extra refresh the timers do not: `wake.set()` on the server and `markSteps(); refresh();` in the page.

**Not verified.** The root cause. I never saw the page stuck.

**The idea, in order.**

1. **Make it visible** (S). Log poll failures and any `build_state()` over 2 s to `state/ui.log` (one line per change, not per poll). Turn the Live header dot amber when the snapshot is older than 3 s, with the age in the tooltip. Today the dot beats green even on old data.
2. **Order the refreshes** (S). Number each `refresh()` and drop an answer older than the one already applied. After a run ends, ask for a fresh snapshot (`/api/state?fresh=1` rebuilds on the spot) and gate from that, not from the state held before the run.
3. **Refresh on `focus` and `visibilitychange`**, and add a "Refresh now" action (S).
4. **A click on a blocked Run shows the reason** (S). The reason is known and only appears as a hover tooltip today.
5. **Server side** (S to M). `Proxy.get()` retries once on 5xx and treats a missing CRD group as an empty list. It raises on anything but 403 and 404 today, which can fail the whole `build_state()` while CRDs are being re-created.
6. **Drop a completed join job** from the graph when its instance is ready, instead of after two minutes (S).

**What it takes.** `app/static/app.js` (`refresh`, `markSteps`, run handler), `app/static/live.js` (header dot), `app/server.py` (`Proxy.get`, `poller`, a route parameter).

**From the modern demo (idea 13).** It polls the graph every 2.5 s and every second while a step runs, instead of one fixed cadence, and keeps a recorded snapshot (`app/tests/fixtures/snapshot_replay.json`) that its tests replay through the drawing code. A recorded snapshot of the stuck moment would turn this bug into a test.

**Done when.** Scale out to 4, run the pooler step and run tab 7 without ever running a status step, and the graph and the Run buttons follow within about 3 s. Before building, run the one-line console check in `COMMENTS.md` Part 2 the next time it freezes, so the fix matches the cause.

## 2. Quick fixes in the Live graph

**Kind and size.** Fix, S. Three small things.

**Klio box (#28).** The "KLIO SERVER" box is drawn gold as soon as the pod exists, healthy or not (`app/static/live.js` lines 155-163); only a corner dot turns green. Gold also means "starting" elsewhere in the graph. Idea: drive the box from the pod state like the PostgreSQL pods (dashed gold and "STARTING" while not ready, a normal solid frame in the Klio teal when ready). I checked: the pod was ready and the dot green while the box was gold.

**Arrow colors (#29).** The Klio arrow is teal and the Barman arrow dark gold, on purpose: different mechanism (Barman archives per segment, Klio streams continuously). Idea: keep both and add a legend line ("gold: archived per segment, teal: streamed continuously"). Different line styles (dashed bursts against a continuous flow) show the real difference and cost more; decide whether you want them.

**Progress in a long step (#25).** Step 6.2 waits silently, up to 15 minutes (`--timeout=900s`). Idea: print the cluster phase and the upgrade job every 10 s in the step output, time one real run and write the duration in the `note`. Not verified: how long it takes on this machine.

**What it takes.** `app/static/live.js`; the 6.2 command in `app/content_more.py`. Run step 6.2 against a live cluster to prove the output.

## 3. Setup that fails loudly

**Kind and size.** Fix, S.

- **`age` optional (#1).** `age` is only used for the Klio encryption key (`00-provision.sh` lines 46-53), yet a missing `age` stops provisioning for everyone (line 10, `die "age is required"`). Idea: skip the Klio key with a warning and let step 7.x say how to create it. Later, make the key a visible step in tab 7, or create it in a one-off container. Not verified: whether Klio accepts a key format other than Age.
- **No inherited `KUBECONFIG` (#3).** `app/server.py` line 38 lets an exported `KUBECONFIG` win over `state/kubeconfig`. On this machine the shell exports one that points at another project, so `python3 app/server.py` by hand reads the wrong cluster. Idea: always use `state/kubeconfig` (or require `DEMO_KUBECONFIG`); `app/reset.sh` has the same pattern.
- **`reset.sh` reports timeouts (#7).** The operator delete runs as `... --timeout=180s >/dev/null 2>&1 && ok`, so a timeout or a stuck CRD is silent and 1.3 may apply on top of terminating CRDs. Idea: say so.

**What it takes.** `00-provision.sh`, `README.md` (prerequisites list), `app/server.py`, `app/reset.sh`, `lib.sh`. Rule 1 of `CLAUDE.md`: provisioning must still end with the UI answering on :8090, safe to re-run.

## 4. A step shows proof, not a claim

**Kind and size.** Fix, S.

**PITR proof (#21).** Step 4.5 says "Both orders are back, to the second", but only prints the table; its `done` is only `healthy("pg-pitr")`. Idea: print a verdict, for example `select count(*) = 2 and max(ts) <= '$TARGET' as recovered_ok from orders`, and the contrast (`pg-main` has 0 orders now). Keep `done` as it is, so the poller gets no new probe. The modern demo has a stronger model (Part 5 of `COMMENTS.md`): 1,000 rows with reserved ids, and the exact counts recovered and on the source as proof.

**One meaning for "done" (#26).** 24 of 55 steps have a `done` derived from the cluster (survives a reload). The other 31 show "ran", kept in page memory only, with the same green dot. Idea: make the two look different on purpose (filled dot and "done" against a hollow ring and "ran"), with a legend per tab, and decide whether read-only steps count toward the tab tick. Giving every step a `done` would mean inventing checks (4.4 leaves nothing to check), which `app/CLAUDE.md` forbids.

**What it takes.** The 4.5 command in `app/content.py`; `app/static/app.js` and `app/static/base.css` for the dot. Run 4.5 in the UI.

## 5. Versions in one place

**Kind and size.** Refactor, M.

**The problem (#8, #23).** The PostgreSQL versions 16.4, 16.8 and 17.5 are typed in step 1.6, 6.1, 6.2, the Klio manifests and `PG_IMAGES` (`CLAUDE.md`, "What the code does not show"). Changing one means changing all, or the nodes pull an image during the demo. They are also old minors; 17.11 and 18.4 exist on ghcr.io (checked), and I found no stated reason for starting on 16.

**Idea.** Settings in `config.env` (`PG_FROM_MAJOR`, `PG_FROM_MINOR`, `PG_TO_MINOR`, `PG_TO_MAJOR`), read by `app/content.py` and used to build `PG_IMAGES`. It also fixes the `config.env` regex trap (only `NAME="${NAME:-value}"` lines are visible to Python). After this, idea 11 is a one-line change.

**What it takes.** `config.env`, `app/content.py`, `app/content_more.py`, `00-provision.sh`, README. `python3 app/check.py` must stay green; run 1.6, 6.1 and 6.2 in the UI.

## 6. The step card: editor, colors, second title

**Kind and size.** Feature, L. One change to the card in `app/static/app.js`; four wishes.

**YAML and SQL in their own editor, a shell box without `EOF` (#4, #30).** 21 of 55 steps contain a heredoc: 18 YAML (1.6, 1.7, 2.1, 2.5, 2.8, 3.2, 3.4, 4.1, 4.5, 6.1, 7.2, 7.4, 7.5, 7.8, 7.9, 7.10, 7.12, 7.14) and 3 SQL (2.4, 4.3, 4.4). Today each card is one plain `<textarea>`. Constraint: the command shown must be exactly what runs. Hiding the `EOF` would break that, so the idea is: the editor saves `state/manifests/<step id>.yaml` when you press Run, and the shown command is `kubectl apply -f state/manifests/2.8-pooler.yaml`. Nothing is hidden and the file name can be copied. Cost: a file write in `/api/run` (name taken from the step id, never from the browser), so `security-review` first, and `app/reset.sh` must clear the folder. Five heredocs substitute shell values (4.5, 7.8, 7.9, 7.10, 7.12): leave those alone. Highlighting is hand-written (YAML keys, strings, comments, SQL keywords); a library such as CodeMirror needs a vendored bundle and Stephen's yes under rule 3.

**Stephen asks again (2026-12-03, filed as idea 15, merged here).** Two requirements, in his words: the `apply` command should call a YAML file, and an editor that shows and edits that YAML should sit just below the terminal (the command box) that runs the command. Read against the design above: the file-based option (`kubectl apply -f state/manifests/<step id>.yaml`) is what he asks for, so it is the one to build; the new facts are the place and the behavior. The editor is part of the step card, directly under the command box, and it opens already showing the file's text (the step's default YAML, or the saved edit). Run saves the editor text to the file first, then runs the command, so the file on disk is what `apply` reads. Questions for the plan: a "Reset to default" button for the editor; what the editor shows when the step has no YAML (no editor); the five steps whose heredoc substitutes shell values (4.5, 7.8, 7.9, 7.10, 7.12) keep their heredoc unless the values move into `config.env` tokens like `@PG_..@`; whether the editor edits the file on disk even when the user changes the command text. The security gate is unchanged: the file name comes from the step id on the server, never from the browser, and `security-review` runs before it is built.

**Color on commands (#31).** Three levels: control commands that act on the cluster (`apply`, `patch`, `delete`, `scale`, `kubectl cnpg promote|restart|fencing|hibernate|backup`, `helm upgrade`) strongest; commands that show the consequence (`get`, `describe`, `cnpg status`, `logs`, `wait`, `psql` selects) medium; plumbing (`echo`, `sleep`, `until`, variable assignments, comments) weakest. About 735 command lines in 55 steps, about 78 look like plumbing. A classifier by first words is a heuristic: test it against all lines. A textarea cannot color text, so either an overlay (transparent textarea over a `<pre>`, fragile with scrolling) or a colored read-only view with an Edit button. Start with the read-only view on one tab.

**A second title (#20).** An optional one-line `what` under the story title, for example 4.4 "Oops" with `DELETE FROM orders; pg_switch_wal()`. 55 short texts to write; `check.py` can require the key later. The story titles stay (Stephen likes them).

**What it takes.** `app/static/app.js` (`stepCard`), `app/static/base.css`, `app/content*.py`, `app/server.py` (`/api/run`), `app/reset.sh`, `app/CLAUDE.md` (recipe). Rule 3 (no framework, no CDN) holds.

**From the modern demo (idea 13).** Its highlighter is small and pure: `highlight.js` is 15 lines (YAML keys and comments), `sql.js` is 30 lines (`sqlSegments` splits the text into comment, string, keyword and plain pieces whose texts joined give the input back, so it is easy to test; it escapes first, then adds spans). Its commands pane is read-only, so it does not solve the editable overlay problem. Its own ideas 14 (more color for the important commands) and 15 (YAML and SQL in separate files) are still "to be started" there: the same wishes, no finished design to copy. Its schema and seeds are real `.sql` files under `app/demo/sql/` that are read, diffed and reviewed as files, which is the file-based direction of option 1 above.

**Decide.** Editor via a file in `state/manifests/` or stdin; read-only color view first or the overlay straight away; the second title as one line or a sentence (I suggest one line).

## 7. The Live graph shows more

**Kind and size.** Feature, M to L. Four parts that share the Platform strip and `build_state()`; build them in one pass.

- **ObjectStore chip (#9).** After step 1.7 nothing shows the ObjectStore: the graph draws the S3 box only inside a cluster, and the server hides the stores (`_names` is stripped by `public_state()`). Bucket names `barman-bucket` and `klio-bucket` are typed into `live.js`. Idea: the server sends `stores: [{name, bucket, endpoint}]` with the bucket read from `spec.configuration.destinationPath`, and the strip gets one chip of the existing style. Optional later: draw the S3 box from the store before a cluster exists.
- **Prometheus (#15).** There is none in the demo (verified): step 2.9 reads the exporter on port 9187 through the API proxy. Idea: one Prometheus pod from one manifest, scraping the pods that expose 9187, shown as a chip with arrows from the instances. kube-prometheus-stack gives a real `PodMonitor` and Grafana but is heavier (image sizes and RAM not measured) and is a new dependency for rule 3. `helm` is already a host prerequisite.
- **Links to the UIs (#17).** `RUSTFS_CONSOLE_PORT` (9001) reaches the server but nothing exposes it; `kind-config.yaml` publishes only 30432. Idea: a port-forward button in the Platform panel, shown only when the thing runs (`st.ops`). A NodePort needs the cluster re-created. The same for Grafana once it exists.
- **Machine stats (#18).** Available without a new dependency (checked here): `docker info` (Docker's VM: 18 CPUs and 16.8 GB) and `kubectl get --raw /api/v1/nodes/<node>/proxy/stats/summary` (node and pod CPU and memory; `kubectl top` does not work, there is no metrics-server). Host load comes from `os.getloadavg()`. Idea: a "Machine" strip read by its own poller every 5 s, never inside `build_state()`. Not measured: how long five node calls take.

**What it takes.** `app/server.py`, `app/static/live.js`, `00-provision.sh` or a new step for Prometheus, `manifests/`, `kind-config.yaml` (only for a NodePort), `app/reset.sh` for anything new, README.

**Measured in the modern demo (idea 13), which answers my "not measured":** reading the kubelet stats summary for all pods of a node took about 33 ms (6 instance pods), against 43 ms per pod for a `kubectl exec`. The kubelet refreshes its figures every 10 to 15 s, so it samples every 5 s in a background thread and the snapshot never waits for it. It computes millicores from the delta of `usageCoreNanoSeconds` over the delta of the kubelet's own timestamps, and shows nothing (never an error) on a first sample, a restart or a pod that is missing. It keeps metrics-server disabled. I confirmed on our cluster that the `stats/summary` endpoint answers (node figures); pod-level fields not tried here.

**Decide.** Prometheus alone or the full stack with Grafana; port-forward button or NodePort.

## 8. Availability tab shows failed writes and the real outage time

**Kind and size.** Feature, M.

**The gap (#22).** In tab 5 the writer is a bash loop with no retry; the graph shows an arrow and no numbers, and step 5.2 only greps the log for "write failed". Stephen wants to see how many transactions failed or were retried.

**Idea.** The writer prints `ok= failed= max_gap=` every 5 s; the server reads the last log line of the one `app-writer` pod through the proxy; the graph shows the numbers next to the arrow. Honest meaning with this writer: successful writes, failed attempts, and the longest gap between two successes (the outage the application feels). "Retried" means nothing until the writer retries, so either drop the word or add a real retry loop and count both. The counters reset when the pod restarts (step 2.8 restarts it), so label them "since the writer started". The contrast is the lesson: failover shows a gap and failures, switchover (5.3) close to zero, rolling restart (5.4) somewhere between.

**Reference.** `~/Code/se-demos-k8s-cnpg-modern` has a workload generator with retries, a ledger, states `reconnecting` and `lost` and an "in doubt" rule for a COMMIT that raised (`app/demo/workload/generator.py`, described in `README_DEV.md`; docs read, code not). Copy the idea, not the generator.

**How it shows on the graph there (README, "On the diagram"; idea 13 has the details).** A box per pod with a dot, a state word (connected, reconnecting, lost after 5 s without a success), achieved orders per second, retries and failed, and an arrow that moves only while the rate is above 0. Green, yellow, red. Use the same states and colors on the existing app-writer pill.

**What it takes.** The writer in step 2.5 (`app/content.py`), `app/server.py` (one more small call per poll, cost not measured), `app/static/live.js`, step 5.2 output.

**Decide.** Keep to ok, failed and longest gap, or add a retry to the writer.

## 9. Reset button: where, when, how it asks

**Kind and size.** Feature, S.

- **Where (#5).** Today only on the Intro tab (`app/static/app.js` line 139). Idea: the top bar, left of the brand, a danger button visible on every tab; keep the id `reset-btn` (`resetDemo()` finds it by id).
- **When (#6).** It is always enabled, even right after provisioning, where a click costs about two minutes (the `empty-buckets` Job pulls `amazon/aws-cli`) for nothing. Idea: enable it only when the cluster holds something the demo created (a `Cluster`, backup, pooler, deployment in `demo`, or an installed operator, plugin or Klio), derived from the state like `done`. Caveat: bucket contents and secrets are not in `/api/state`, so a half-removed demo shows it disabled; add a cheap "dirty" flag or accept `./99-deprovision.sh && ./00-provision.sh`.
- **How it asks.** Top left is where the eye lands first and Reset wipes everything. The browser `confirm()` is one Enter away. Idea: a small in-page dialog that says what will be removed and needs a click on a red button, not Enter.

**What it takes.** `app/static/index.html`, `app/static/app.js`, `app/static/app.css`; no server change.

**From the modern demo (idea 13).** It has no single Reset. Its header **Delete** menu removes what the demo installed one piece at a time, in a safe order (cluster, plugin, object store, operator), and there is a loop mode that deletes everything and starts again. A piecewise delete would also answer "why Reset on the first run": a piece that does not exist is simply not offered.

## 10. Bash console that does not block the screen

**Kind and size.** Feature, S to M.

**The problem (#2).** The console is a locked modal (`.modal-back`, `position: fixed; inset: 0`, `m.pin(true)`): Escape and a backdrop click do not close it, and the step cards and the Live panel are hidden while it is open. The shell itself is right (the demo's own kubeconfig).

**Idea.** First a Minimize button that collapses it to a bar at the bottom and keeps the shell alive (S). If you want to type and watch the graph together, a docked bottom drawer (about 30% of the height, drag handle) that the page scrolls above (M). The SQL console uses the same `openModal` and would need the same treatment or stay as it is.

**What it takes.** `app/static/app.js` (`openBashConsole`, `openModal`), `app/static/app.css`.

## 11. Start on PostgreSQL 17, upgrade to 18, prove a new feature

**Kind and size.** Feature, L. After idea 5.

**Idea (#23, #24).** `pg-main` starts on 17 (minor update 17.5 to 17.11, a current 17.x) and step 6.2 upgrades 17 to 18. After 6.2, one extra step proves a new feature on the upgraded cluster, for example `select uuidv7();` (fails on 17, works on 18), next to the existing check that the rows are still there. PostgreSQL 18 notes (page fetched, keywords found, not read in full): asynchronous I/O, `uuidv7()`, B-tree skip scan, virtual generated columns, OAuth, and `pg_upgrade` now retains optimizer statistics, which fits the in-place upgrade of 6.2.

**What is possible (checked).** `ghcr.io/cloudnative-pg/postgresql:18.4` exists. PostgreSQL 19 is not usable: the docs page shows a release date of 2026-11-19, but the image does not exist under the tags I tried (`19`, `19.0`, `19beta1` to `19beta3`, `19rc1` all 404; other tag forms not tried). Do not promise 19 until the image exists and the upgrade has been run.

**Not verified.** That CloudNativePG 1.30.1 supports the in-place upgrade to 18, that the Barman Cloud plugin v0.15.1 and Klio v0.0.20 (experimental) work with 18, and that `uuidv7()` is as I read it in the notes. Until tested, keep Klio on 17.5.

**What it takes.** `config.env` (after idea 5), steps 1.6, 6.1, 6.2, the restore and Klio manifests, the intro text, README; run the Upgrades and Klio tabs end to end.

## 12. Fix the dangling `../cnpg` reference

**Kind and size.** Docs, S.

**The problem.** `CLAUDE.md` (line 7) and `README.md` (lines 5 and 28) say the original script-driven demo lives in `../cnpg` and map its numbered scripts to the tabs. `~/Code/` has no `cnpg` folder (verified), and I found no `dashboard_install.sh`, which the README names. The README's mapping points at something that cannot be read, and the "do not change that folder" rule in `CLAUDE.md` protects nothing.

**Idea.** Stephen says which folder it was (candidates: `demo_cnpg_kind`, `demo_cpng`), or that it is gone. Then fix the paths in both files, or mark the mapping as historical (rule 6, docs follow the change).

## 13. Bring the modern demo's best graph ideas into the Live graph

**Kind and size.** Feature, M to L in five phases. Each phase is useful alone, so stop wherever it is enough.

**Source.** `~/Code/se-demos-k8s-cnpg-modern` (the docker-compose and k3s variant, 103 commits). Read: its `README.md`, `README_DEV.md`, `version.md`, `Branch ideas.md`, the screenshot `images/demo.png`, and the sizes and names of `app/static/js/graph/*.js` (670 lines in 11 files). **Not done:** I did not run that demo, and I did not read most of its drawing code, so "improved the demo" below is what its own docs and version history claim, not something I measured. My demo cluster (`cnpg-demo`) did not exist when I wrote this (`kind get clusters` was empty), so nothing was tried against a live cluster, and no code in this repo was changed.

### A. The ideas that improved that demo, ranked by what they would do here

| Rank | Idea there | What it changed (from its docs) | Fit here |
| :-- | :-- | :-- | :-- |
| 1 | **Transaction workload**: a write pod and a read pod with retries, shown with state, orders per second, retries, failed and p95 | The audience sees what an outage costs the application, not only what the pods do | High, one pod and a lighter version (idea 8) |
| 2 | **Status words on every box**: `starting`, `not ready`, `crash looping 4x`, `terminating`, `no pod`, and `old pod terminating` during an operator upgrade | A broken or changing pod is readable at a glance, for the operator and plugin as well as for instances | High, cheap (phase 1) |
| 3 | **Kubernetes events card** under the graph, newest first, each row with the time since the start of the demo (`+00:07`) | It shows what Kubernetes decided, in order, next to the picture | High, but the clock needs a different source (phase 4) |
| 4 | **Size badge** on each cluster (`disk 41.3%`, green below 70, yellow to 85, red above) and a **disk guard** that pauses the writes at 70% | Shows how full the volume is without any workload, and protects the laptop | Badge: high. Guard: low (it needs a workload that can be paused) |
| 5 | **CPU per instance** (`cpu 71m`) from the kubelet stats summary, sampled every 5 s in the background | Shows what a failover, a clone or an upgrade costs | High (phase 2) |
| 6 | **Object store panel**: bucket status, object count and size, the list of base backups, WAL archive files and size | The archive is visible as a thing that grows | Medium: we already draw a cylinder with sizes, a backups table and "WAL ARCHIVE" |
| 7 | **Phases of a running step** shown on the frame (`Seeding the history`, `Backing up`) | A long step explains itself | Medium, same idea as improvement 2 (progress in step 6.2) |
| 8 | **Held start**: the workload pods start held while the seed and the backup run, then are released | Numbers are not polluted by setup | Low |
| 9 | **Metrics tab**: one table per cluster, titled with the cluster's name | Replaces a raw metrics dump | Medium, replaces step 2.9's grep |
| 10 | **Delete menu** (piece by piece, safe order) and **Run in loop** | Cleanup without a wipe | Medium (idea 9) |
| 11 | **Process**: an ideas file with plans, `version.md` with "verified / not verified", a recorded-snapshot replay test, scenario captures of the graph | Changes are checked and explained | Medium: copy the habit of recorded snapshots, not the framework |

What I would **not** copy: the Flask and docker-compose architecture, the Python step DSL, the distributed (remote cluster) topology, the pause and settings pop-ups of the workload (the writer here stays one pod, one pill, one arrow, as Stephen likes, comment #11), the disk guard, and the held start.

### B. Element by element: that graph against ours

Ours is already close on instance boxes. Verified in `app/static/live.js` and `app/server.py`: role and ready dot, image, replication state and lag, LSN on the primary, restarts, node, PVC row, jobs (join, restore), hibernated volumes, fencing, pooler and writer pills, S3 and Klio boxes, a backups table, header and legend.

| Element | Modern demo | Ours today | Data we already have | Gap | Size |
| :-- | :-- | :-- | :-- | :-- | :-- |
| Instance box | role, version, backends, lag, cpu, PVC row | role, image, lag or LSN, restarts, node, PVC row | `repl`, `lsn`, `restarts` | backends and cpu | S + S |
| Status words on operator and plugin | box with dot, word, old pod terminating | chip with a dot, red or green only (`updatePlatformPod`) | pod `status`, `ready`, `restarts`, `deleting` | words for starting, not ready, crash looping, terminating, no pod | S |
| Writer | box with state, orders per second, retries, failed, p95 | one pill `app-writer`, arrow to `-rw` or pooler | `app` pod, `st.app.host` | counters and a state (idea 8) | M |
| Size badge | `disk 41.3%` colored | none | `size` (the `app` database, from the probe) and the PVC size (`st.pvcs`) | percentage, thresholds, badge | S |
| CPU per pod | `cpu 71m` | none | none | a sampler for the kubelet stats summary | M |
| Events card | 40 rows with elapsed time | none | none (not read) | read `/api/v1/namespaces/demo/events` through the proxy, a card, a clock zero | M |
| Object store panel | bucket, objects, base backups, WAL files and size | cylinder with size, "WAL ARCHIVE", backups table | `stor.barman`, `stor.klio`, backups, `arch.ok` | WAL file count, bucket status chip (idea 7 ObjectStore chip) | S |
| Header chip | `3/3 instances ready, primary pg-demo-1` | `ready/instances` per cluster in the band footer | clusters | one chip in the header | S |
| Cadence | 2.5 s idle, 1 s while a step runs | fixed 1.2 s | job state | switch the page timer on job state | S |
| Remote cluster, streaming between clusters | drawn | not applicable | | skip | |
| Workload frame, pause and gear pop-ups | drawn | not applicable | | skip | |

### C. The replication, in five phases

Each phase lists what to build, in which file, and the check. Every phase keeps the rules in `CLAUDE.md`: stdlib only on the server, no framework or CDN on the page, a reload (not a restart) for `app/static/` changes.

**Phase 1: status words and one header chip (S, no new data).** Replace the green or red chip of the operator, plugin, RustFS and Klio pods by the modern demo's table: ready (no word), `starting` (pending or container creating, or not ready for less than about 30 s), `not ready`, `crash looping Nx` (a waiting reason such as `CrashLoopBackOff`, or restarts with not ready), `terminating`, `no pod` (the Deployment has no pod). Show the word next to the name and keep the existing look when ready. The pod state fields are already in the snapshot (`status`, `ready`, `restarts`, `deleting`). During the operator upgrade (step 6.4) show the new pod `starting` beside the old one, then `old pod terminating` (the modern demo counts the other pods being deleted). Files: `app/static/live.js` (`updatePlatformPod`, `podStyle`), `app/static/app.css`. Check: render the function headlessly on five hand-built pod states (the harness I used for #12 can do this), and run 6.4 in the UI. It also gives the Klio box its states (improvement 2).

**Phase 2: disk badge, backends and CPU on the instance box (S + M).**

- **Disk badge:** `disk 41.3%` on each cluster header: the largest instance database size over the PVC capacity, green below 70, yellow to 85, red above. We have `size` (it is `pg_database_size` of the `app` database only, so the modern demo's "largest instance database size" differs slightly) and `st.pvcs[].size`. Caveat from the modern demo: on `local-path` volumes the size is declared, not enforced, so the percentage can pass 100. Files: `app/server.py` (`build_state`, the probe), `app/static/live.js`.
- **Backends:** add `count(*)` of client backends to the probe SQL and print `3 backends` on the instance box. My idea, not tried.
- **CPU:** a background sampler thread (every 5 s) that reads `kubectl get --raw /api/v1/nodes/<node>/proxy/stats/summary` for the nodes that have instance pods, computes millicores from `usageCoreNanoSeconds` deltas with the kubelet's own timestamps, and gives `null` on a first sample, a restart, a new pod uid or a missing pod. The snapshot reads the last values and never waits. Measured there: about 33 ms for 6 pods. Files: `app/server.py` (a small class next to `Proxy`), `app/static/live.js`. This is also where the "Machine" strip of idea 7 gets its per-node numbers.

**Phase 3: writer states and numbers on the existing pill (M).** This is idea 8, shaped like the modern demo. The writer prints `ok= failed= max_gap=` every 5 s; the server reads the last log line of the one writer pod; the pill shows a dot and a word (`connected`, `reconnecting`, `lost`), orders (writes) per second, failed and the longest gap. Rules taken from that demo: `lost` after 5 s without a success; green, yellow, red; the arrow moves only while the rate is above 0, and stands still dashed when connected but sending nothing. The `-rw` and `-ro` pill arrows to the Postgres pods can move only while the writer's rate is above 0 (it does this per cluster there). Keep it one pod, one pill, one arrow (#11). No sliders, no pause button, no read pod.

**Phase 4: the events card (M).** A card under the graph with the latest 40 events of the `demo` namespace: kind, reason, message and the time since the start of the demo. The server reads `/api/v1/namespaces/demo/events` through the existing proxy (a cheap read, not measured). **The clock zero is the catch:** the modern demo stores `demo_started` in a state file when the first step runs. `CLAUDE.md` here says nothing about progress is stored. So derive the zero from the cluster: the creation time of the oldest object the demo made (the operator Deployment or the oldest event), or keep it in page memory and say so. The events also answer "what did Kubernetes do about my command?", which is the point of the Live panel, and they would help find the stale-page bug (idea 1) because they show what happened while the graph did not move. Files: `app/server.py` (`build_state`), `app/static/live.js` (card), `app/static/app.css`.

**Phase 5: smaller things (S each).** The object store panel gets the WAL file count and a bucket status chip (ties to the ObjectStore chip of idea 7); the page polls every second while a step runs and every 2.5 s otherwise (a cadence change in `app/static/app.js`); the Metrics tab replaces the grep of step 2.9 with one table per cluster, titled with the cluster's name (needs Prometheus or a parse of the exporter output, idea 7).

### D. How to check it

- A recorded snapshot of a real moment (4 instances, a join job, a failover) saved as JSON and replayed through `live.js` in Node. This is the modern demo's `snapshot_replay.json` habit, and it is what I did by hand for #12. Node is already used for the syntax checks under Commands; a render check would be one more line there and a fixture file, with no new dependency.
- `python3 app/check.py` stays for the step wiring. A phase that changes `build_state()` is proven on a live cluster and says so (rule 5).

### E. Risks and open points

- **Width.** Our band is 760 px wide (`W = 760`) with a 540 px cluster box; the modern graph is wider and has two rows of boxes. Phase 2 adds text to a 120 px tall box that already holds 4 lines; check it with 4 instances (the pod width falls to about 94 px).
- **Cost of `build_state()`.** Backends and disk go into the existing probe (one SQL call). CPU and events must not slow it down: the sampler runs on its own thread, events are one more proxy read.
- **Rule 3.** No new dependency in any phase.
- **Not verified:** that the modern demo's drawing code is as small and clean as its docs say; that our probe's `size` is enough for the badge; the cost of reading events; how the kubelet summary behaves on pod restarts in our kind cluster.

**Decide.** Which phases (I suggest 1, 2 and 3 first, then 4); whether the clock zero may be derived from the cluster (my suggestion) or stored; whether to copy the recorded-snapshot check.


## 14. The Intro picture is an animation, not the live cluster

**Kind and size.** Fix, S. Maturity: Not started (a comment and the facts below, no plan folder).

**The problem.** On the Intro tab (`00`), the "How it fits together" picture (`ARCH_SVG` in `app/static/app.js`, a hand-drawn SVG) looks like a status view: animated dashed arrows (`.gflow`, `.arch .gold|blue|teal` in `app/static/app.css`), green dots, "Cluster in healthy state", "WAL ARCHIVE ✓". Nothing on the page says that it is a fixed drawing that reads nothing from Kubernetes. A first-time viewer can take the green dots for a real health check and wonder why it never changes. The real, polled graph is the Live cluster panel (`live.js`, fed by `/api/state`), which is only visible on the demo tabs.

**Idea.**
1. A caption under the picture and a small badge on its corner, for example `ILLUSTRATION · animated, not live`, with the same look as the other legends.
2. A line that points to the real thing: "The live version of this picture is the Live cluster panel on every demo tab", with a button that opens the first demo tab (`show("platform")`).
3. Optional: drop or grey the status marks that suggest a health check (the green dots, "Cluster in healthy state", the check mark) so the drawing shows structure and flow only. This is a design choice for Stephen.

**Open decisions.** (a) Wording of the badge. (b) Keep or grey the green dots and the "healthy" text. (c) Whether the Intro could instead embed the real Live graph once a cluster exists (larger change, depends on idea 13 and on what to show when no cluster exists).

**How to check it.** Reload tab `00` with and without a demo cluster: the badge and the line are visible in both cases and the link opens the first demo tab. `node --check app/static/app.js` and `python3 app/check.py` stay green. Look at it in a browser, because the render check does not draw the Intro page.

**Files.** `app/static/app.js` (`introPage`, `ARCH_SVG`), `app/static/app.css` (`.arch`), and `README.md` if the Intro is described there (rule 6).

## 15. The `apply` command calls a YAML file, with an editor under the command box

**Merged into idea 6** (2026-12-03): same files (`app/static/app.js` `stepCard`, `app/content*.py`, `app/server.py` `/api/run`, `app/reset.sh`), same data (the 18 YAML heredocs), same security review, one change to the card. The text, the open questions and the design are in idea 6, under "Stephen asks again". Maturity: Not started, as idea 6 stage 3 (deferred).

## 16. Live graph layout, round 2

**Kind and size.** Feature, M. Comments #32, #33, #34. Maturity: Not started.

**What.** (a) The Laptop and Docker VM chips move from the Platform strip to a footer bar of the page; the RustFS console button stays where it is (Stephen likes it). (b) The app-writer and the pooler are drawn as pods like the instances (name, state word, dot, one line of numbers), as in the modern demo. (c) The client side becomes one vertical stack: writer and/or reader, pooler, services rw, ro, r, then the pods.

**Facts.** `machineChips`/`updateInfoChip` and `pill()` are in `app/static/live.js`; the data for (a) is `machine` in `/api/state` and does not change. The writer's arrow already follows the host it really connects to (through the pooler or straight to `-rw`); (c) moves every coordinate, so the render check scenarios "through the pooler" and "direct to -rw" are the test. There is no reader in the demo (verified), so the reader box exists only if idea 19 adds one.

**Evaluated against other ideas.** It touches the same function and the same coordinates as idea 17 (object store) and idea 19 (reader), so build 16 first and let 17 and 19 use its layout. Not merged: different data, and 16 stands alone.

**Decide.** Footer on every page or only on the demo tabs; whether the three services stay as boxes or become thin bars.

## 17. The object store shows the backups; a restore shows its source

**Kind and size.** Feature, M. Comments #35, #36. Maturity: Not started.

**What.** The S3 box lists its base backups (name, time, size when known) instead of only a status word, as in the modern demo. In a restore, the box and the arrow say that the data comes from the backups of `pg-main` in the same bucket, not from a store of the restore cluster. The same for the Klio tiers.

**Facts.** Today the backups are a table under the graph (`bks`, the newest ten of all clusters); the recovery arrow starts at the restore cluster's own cylinder (`live.js` 205 and 235-241); `c.source` names the source cluster. This is rank 6 of the table in idea 13 ("Object store panel"), which is built in part: build them as one change, and note it in idea 13 when this is built. Depends on 16 for the layout.

**Decide.** Keep the backup table as a detail below or remove it; show sizes only when the store can be read (RustFS bucket listing, a new read) or only what the Backup resources hold.

## 18. A small AI helper in the Bash console

**Kind and size.** Feature, L. Comment #37. Maturity: Not started. **Needs Stephen's yes first (rule 3).**

**What.** In the console, a way to ask "how do I see why the replica is lagging?" and get a command to run and a line of why, so the audience learns the inspection commands.

**Not decided.** An earlier answer was a mistake and was withdrawn on 2026-12-03. One fact holds for every option that uses a key: it must not go in `config.env`, because that file is tracked in git, and the rule "never read `state/kubeconfig` or `keys/`" shows that secrets stay out of the repo. Read it from the environment variable `ANTHROPIC_API_KEY` of the shell that starts the UI (`app/start.sh` passes it through), say so in README.md, and keep the helper off, with a visible reason, when the variable is missing. For option (1) below no key is needed. Still to settle in the plan: the model (a small, cheap one is enough for command hints), a cap on the question and answer size, and rule 3's written reason.

**Options.** (1) Call the local `claude` CLI from the server in print mode: uses the account already connected, no key in the repo, no Python dependency, optional (this laptop has it at `~/.local/bin/claude`; README.md does not list it). (2) An API key in `config.env` and a `urllib` call to the Anthropic API: standard library only, but a secret and a cost. (3) An embedded local model: rejected, too large for this repo. Recommendation to discuss: option 1, shown only when the CLI is found.

**Cautions.** The helper only suggests; it never runs a command and gets no tools. Cluster output leaves the laptop when it is sent: the UI says so. The CLI flags are read from the docs in the plan, not assumed. `security-review` before the route is added to `class H`.

**Decide.** Which option; whether the answers may include cluster output; where it appears (a pane beside the shell, or a `?` command inside it).

## 19. A "Workload" tab next to Kubernetes events

**Kind and size.** Feature, M. Comment #38. Maturity: Not started.

**What.** Two tabs on the events card: "Kubernetes events" and "Workload". Workload keeps a short history of the app's counters, shows at the top the totals (retries, failures, time disconnected), and one row per logged event with the counters at that time.

**Facts.** The writer prints `HH:MM:SS <result> ok=N failed=N down=S gap=S max=S`; `app/writer.py` parses it and the server keeps only the last sample. The writer has no retry and there is no reader (verified). History needs a bounded list in the server (a few hundred samples).

**Evaluated against other ideas.** Built on idea 8 (counters) and #22; it needs the reader from idea 16 if a reader is wanted. Not merged: a new tab and a new list in the state.

**Decide.** A real retry in the writer (changes the meaning of "failed") or log failures only; a reader pod (a new step) or the writer alone.

## 20. Namespaces in the Live graph

**Kind and size.** Feature, M to L. Comment #39. Maturity: Not started.

**What.** The namespace of the main PostgreSQL cluster (`demo`) is always drawn as a frame around its pods. Every other namespace is a small chip in the Platform frame, labelled with its name. Clicking the label opens that namespace as a frame on the diagram with its pods; each open frame has a minimize icon (back to a chip) and a hide icon (off the diagram, chip stays).

**Facts.** Pods carry `ns` in the state already; the graph groups by cluster, not namespace. Namespaces in use: `demo`, `klio`, `default` (RustFS) and the operator's. The server reads only `demo` and `klio` for events, secrets and services, and the graph draws only operator, S3 and Klio pods outside the clusters, so `cert-manager` or `cnpg-system` pods are not in the state: opening them needs a new read and a decision about what to list (all pods, or only the demo's). Open and hidden state lives in the page session (like the minimized console), never in the server.

**Evaluated against other ideas.** It rebuilds the same drawing code as idea 16 (vertical stack, pods), and the Platform chips of idea 7 become the "closed" form. Build 16 first; 20 then adds the frames around what 16 lays out. Not merged: different state (open and hidden namespaces) and a new read for more namespaces.

**Decide.** Which namespaces become chips (only the four above, or every namespace with pods); whether a frame opened on the diagram pushes the cluster down or floats beside it; the icon shapes (minimize, hide).

**How to check it.** A render check scenario per state: only `demo` open; `klio` opened from its chip; minimized back; hidden. The chip must survive a page reload as closed. Reload while a frame is open: it returns to closed.

## 21. Expand gives the Live graph space, not a zoom

**Kind and size.** Feature, M to L. Comment #40. Maturity: Not started.

**What.** (a) In the expanded view the nodes (pods, chips, services) keep the size they have in the small view, and the diagram gets room: it draws for the width it has, rows of pods wrap onto a second line, and the services, Platform chips and object store spread out so more nodes fit and read better. (b) A "pop out" button opens the graph in a separate browser window, for a second monitor.

**Facts.** Today Expand only toggles the class `full` (`toggleFull` in `app/static/live.js`): a fixed overlay with the same SVG, 760 units wide (`W = 760`), scaled up to at most 1100 px. The layout constants are fixed: one pod row of `cw = 540` units and pods at most 170 wide, so more instances make narrower pods. One cluster band is `BAND = 372` high and the viewBox grows only by band.

**How.** Make `W` a parameter of the draw function (from the container width, with the small view keeping 760), so the same code draws both sizes; pod width and font sizes stay constant and the row wraps (new rows add height to the band). The render check already runs the draw function with a stub DOM: add a scenario per width (760, 1400) with 3 and 6 instances and check that no pod overlaps another and that pod width is the same in both. For the pop-out: `window.open("/?view=live")` from a click (popup blockers need a user click), a page that loads the same scripts and shows only the Live panel; it polls `/api/state` itself (about 1 ms per call, measured earlier), uses the existing refresh-ticket logic, and `_ok_host`, `X-Demo` and the 127.0.0.1 bind are unchanged because it is the same origin.

**Evaluated against other ideas.** It rewrites the same coordinates as idea 16 (vertical stack, pods as boxes) and idea 20 (namespace frames). Build 16 first, then 20 and 21 together, or 21 right after 16: the width parameter is easier to add before 20 adds frames. Not merged: a different change (responsive width, a second page) with its own risks.

**Decide.** Wrap rows or scroll sideways when a row is too wide; whether the pop-out window and the main page both show the "Reset" and other controls (suggest: the graph only); whether Expand stays an overlay or becomes a docked panel.

**How to check it.** The render check scenarios above, then a look in a browser at 760, 1100 and 1800 px wide with a scale-out to 4 instances (step 2.6), because the render check does not draw pixels.

## 22. Reset in parts: back to the start of a chosen tab

**Kind and size.** Feature, M. Comment #41. Maturity: Not started.

**What.** A drop-down on the Reset button listing "Back to the start of: 01 Platform, 02 Cluster, 03 Backup, 04 Recovery, 05 Availability, 06 Upgrades, 07 Klio", next to today's "everything". It removes what the chosen tab and the tabs after it created, so a presenter can redo a tab without the 2 minutes (and the re-install of the operator, plugins and buckets) of a full reset.

**Facts.** `app/reset.sh` is one linear script and `/api/reset` runs it with no argument (`server.py` line 819). The Reset button, its dialog and its "only when there is something to reset" rule are idea 9 (`markReset`, `confirmReset`, `resetDemo` in `app/static/app.js`). Tabs depend on each other, so only a suffix is safe: removing the operator (01) while a cluster (02) exists leaves an unmanaged cluster. Tabs 05 and 06 change the running cluster instead of creating objects, so they cannot be undone by deleting; their entries reset to the start of 02, or are left out. **Not verified:** the exact objects of each tab (the plan builds that table from the step commands); whether 07 (Klio) depends on 02 to 06 (it looks independent, so "reset 07 only" may be offered).

**How.** `reset.sh` takes one argument, the tab id, checked on the server against the fixed list of tab ids (the browser never sends text that reaches a shell; the argument is passed as one argv element, not interpolated), and runs the sections of the script that belong to that tab and the later ones. The script's sections are already in this order (workloads and clusters, Klio, operators and plugins, buckets); the work is to split them per tab and keep `CLAUDE.md`'s rule that a step that creates a new kind of object is added to `reset.sh`, now with the tab it belongs to. The dialog says what will be removed. The "something to reset" rule becomes per tab (`leftovers` in the state would need to say which tab owns each object).

**Evaluated against other ideas.** It extends idea 9, which is built (`e37701a`), and uses the same files: not merged, 9 is done and this changes the script's structure. It also feeds idea 11 (the upgrade path) and the "run a tab again" wish of comment #10. Security: `/api/reset` stays POST with `X-Demo`; `security-review` for the new argument.

**Decide.** Suffix only ("from tab N to the end") or also single tabs where safe (07); what 05 and 06 do; whether the drop-down also offers "reset the page marks only" (no cluster change).

**How to check it.** `bash -n app/reset.sh`, `python3 app/check.py` (a check that every tab id is in the reset list, and that no step creates an object kind missing from the list, built from the step commands), and a live run per entry on the demo cluster: reset from 07, then from 04, then from 02, each time `kubectl get` the objects of the later tabs and see them gone and the earlier ones still there.

## 23. A storyline document for the demo, and a way to keep it true

**Kind and size.** Docs, M. Maturity: Low (findings and options written, decisions open).

**The question.** Where is the document that gives the storyline of the demo, and how does it evolve?

**Facts (read in the repo, 2026-12-03).** There is no such document. The story is spread over four places: the README's "What you do" table and its presenter run order with minutes per tab (for example "Recovery (8 min)"); the `lede` of each tab and the title, `what` line and text of each step in `app/content.py` and `app/content_more.py`; the Intro page (hero and one pillar per tab, built from the tabs in `app/static/app.js`); and the writing advice in `app/CLAUDE.md` ("write for a demo audience that sees the command and the Live graph at the same time"). Nothing says who the audience is, what each tab must leave them with, what the one thing to watch in the Live graph is at each point, or how the tabs hand over to each other. Ideas that add or reorder a step (a PostgreSQL 18 feature, a Workload tab, reset by tab, an AI helper) have no document to be checked against, and the wish for a second title (#20) came from the same gap.

**Idea.**

1. **One document, `docs/storyline.md`,** as the source of truth for the narrative: the audience and the promise in one sentence; the arc tab by tab, each with the question it answers, the key message, the one thing to watch in the Live graph, the moment that should land, the minutes, and the hand-over to the next tab; what is said on stage versus shown; what is cut for a short version.
2. **A way to evolve it.** Each idea in the ideas files gets a "Story impact" note (none, adds a step, changes the order, changes the message). A branch that changes the story changes `docs/storyline.md` in the same commit (rule 6 of `CLAUDE.md`), and the `version.md` entry reads its "Impact on the demo" from the story's point of view. After a batch of ideas, the person who presents the demo reads the story again; judgement about the story stays with that person.
3. **A check.** `app/check.py` can fail when a tab or step id of the content has no line in the storyline, and when the README table and the Intro pillars disagree with the tabs (one source, rule 4).

**Decide.** Who owns the story (the developer, or the presenter of each demo); whether the README table and the Intro pillars are generated from the content or only checked against it; whether the storyline lives in this repo or in a shared place (idea 24).

**How to check it.** A dry run with a presenter who has not built the demo, timed against the minutes in the document; the check above in `python3 app/check.py`.

## 24. Reusable best practices across demos

**Kind and size.** Docs, M to L. Maturity: Low (facts and options written, decisions open).

**The question.** How are best practices reused from one demo, or one repo, to the next: graphics, titles, naming, animation, layout, flow, performance, caching, interoperability, Git commits, and registering comments and ideas?

**Where each sits today (read in the repo; "not examined" where I have not looked).**

| Topic | Today | What reuse could be |
| :-- | :-- | :-- |
| Graphics | The Live graph is SVG drawn in `app/static/live.js`; the Intro picture is a hand-drawn SVG; icons come from `app/static/icons/`; the modern demo's graph was studied for idea 13 | One short style sheet: colors, shapes for pod, service, store, writer; the recorded-snapshot habit (render check fixtures) |
| Titles | A story title per step, kept on purpose, and a one-line `what` under it (idea 6) | A title convention in the storyline (idea 23): what a title says and what the second line says |
| Naming | One place per name in `config.env` (clusters, namespaces, versions); step ids like `2.5` | A naming section: one name in one place, same names across demos so a presenter can move between them |
| Animation | CSS `flow` dashes for traffic, `popin`, `promo`, `beat` for pods, and `prefers-reduced-motion` is honored (read in `app/static/app.css`) | A vocabulary of what each motion means, in the legend (idea 14 shows that the Intro animation is easy to read as live) |
| Layout | Fixed 760-unit graph, Platform strip, events card; ideas 16, 20 and 21 change it | A layout spec: where status, platform, cluster, store and events go, and what happens at larger sizes |
| Flow | Step gating (`NEEDS`, `REQS`), a presenter order with minutes in the README | Flow lifted from the workshops on this machine (names only: `cnpg_openshift_workshop_*`, `PG-on-Kubernetes-Workshop`, `cnpg-playground`, `demo_cnpg_kind`, `demo_cpng`; not examined) |
| Performance | One background poller, `/api/state` about 1 to 1.4 ms (measured once, 2026-12-02), page poll 1.2 s | A budget (for example "state build under 50 ms") and a check that measures it |
| Caching | The state snapshot is published whole and never replaced by an older one; `?fresh=1` after a step; the Docker image cache is kept by provisioning | A rule: what is cached, how long, who invalidates. The "stale page" bug (8 reports) was never diagnosed and behaves like a caching bug |
| Interoperability | `kubectl`, `kind`, standard library only; the modern demo runs on docker compose | A common step format (data) that both demos read, or an export of the steps as a Markdown runbook. Not verified as feasible |
| Git commits | `docs/workflow.md`, `CLAUDE.md` (branches, `version.md`, squash) and idea B1 | One short commit guideline shared by repos, in a shared user-level instruction or a skill |
| Comments and ideas | `Branch ideas.md` and `Ideas for improvement.md` with maturity and scope | A skill that does "add idea, judge scope, add to main" in any repo, with the same templates |

**Idea.** One folder of short practice notes (rule, example, where it is used) per topic, reached by a pointer from `CLAUDE.md`; a skill for the procedures that repeat (capture an idea, write a `version.md` entry, commit); a check wherever a practice can be checked; and the habit that a decision made twice in two repos is written down once. Start with the topics that already have evidence here: the storyline (idea 23), the animation and legend vocabulary, committing to Git (idea B1) and registering ideas.

**Decide.** Where shared practices live (this repo, or a shared repository or plugin); which topics first; whether other repos get the practices by copy or by reference.

## B1. Record in Git and on GitHub which ideas were built, and what they mean

**Scope.** Branch: it is about how this experiment's work is recorded and whether the record helps the next iteration. The conventions it produces (trailers, issues, tags) would then be adopted by `main`. Maturity: Low (findings and options written in `Experiment report.md`, section 10; decisions open with Stephen).

**Findings (read from the 16 run commits).** One idea or part of one per commit, 11 of 16 with Decision, Confidence, what Ran and what was NOT run; but only 1 of 16 subjects is 72 characters or less, 6 of 16 bundle several ideas, the idea-to-commit link is a hash typed by hand, the status lines are free text, and GitHub shows no pull request, issue or release. One commit writes `#7` for a comment, which GitHub links to issue 7. The rules for ideas were not in the repo until `9578250` (`CLAUDE.*` was ignored).

**Options.** Short subject plus trailers (`Idea:`, `Idea-status:`, `Part-of:`, `Confidence:`, `Verified:`); one GitHub issue per idea with maturity and status labels, closed by `Closes #N`; one pull request per run merged with a merge commit; an annotated tag per run (`v5`, as `v1` to `v4`); a `commit-msg` hook or a Claude Code hook; `.github/` issue and pull request templates; a status table generated from the trailers.

**Decide.** Which of these to adopt, in the order of the report; whether a GitHub Actions workflow is acceptable.

## B2. A browser check run by Claude

**Scope.** Branch: it tests the experiment's open cost, the person's time spent checking. Maturity: Not started.

**What.** The run left a list of things never exercised in a browser (the Reset dialog, console Minimize, click-to-edit, tab 7, steps 5.4 and 6.4). Test whether Claude can drive a browser against `http://localhost:8090`, exercise them and report pass or fail with a screenshot, so the person only reads a short list. Compare the minutes of the person with and without it. Browser tools were declined earlier in this work and only headless Chrome screenshots were used: needs Stephen's yes to use a browser tool.

## B3. A control run on the slow path

**Scope.** Branch: it is the missing comparison of the experiment. Maturity: Not started.

**What.** Build one mid-sized idea (for example idea 22 or idea 14) the way `CLAUDE.md` describes: the grilling session with Stephen, the plan at High maturity, then one commit per line item. Record the person's minutes, Claude's minutes and the cost, and compare with the free run's average (about 3 minutes and about 2 USD per idea built). The point is to see what the questions to the person buy, since the free run replaced them by logged assumptions.

---

## Not ideas, kept out on purpose

- **Loosening the security checks** in `class H` (`_ok_host`, `X-Demo`, 127.0.0.1). None of the ideas above needs it.
- **Storing step progress on the server.** `CLAUDE.md` says nothing about progress is stored on purpose; idea 4 keeps it that way.
- **Importing code from the docker-compose variant** (`se-demos-k8s-cnpg-modern`). Rule 3 rules it out; copy ideas and cite the source.
