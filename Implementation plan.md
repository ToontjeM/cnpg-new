# Implementation plan

How to build the ideas in `Ideas for improvement.md` (13 ideas, from `COMMENTS.md`), merged into 11 work packages. Written for the developer (or the delegate) who builds them. Nothing here is built; written on the branch that was active (`Stephen_test`).

**Merging.** Ideas whose implementation touches the same code are one package, so each file is opened once and each change is reviewed once. The table shows what was merged and why.

| Work package | Ideas merged | Why they are one package |
| :-- | :-- | :-- |
| **WP0** Test harness and a live cluster | (new, from the modern demo, idea 13 part D) | Every later package needs a cluster and a render check |
| **WP1** The page follows the cluster | 1, and the cadence item of 13 | One bug, one set of files (`app.js`, `live.js`, `server.py` poller) |
| **WP2** Scripts and docs that fail loudly | 3, 12 | Both are shell scripts and docs, no UI |
| **WP3** Platform strip and status words | 2 (Klio box, arrow legend), 7 (ObjectStore chip), 13 phase 1 and the object store part of phase 5 | All are `live.js` chips and boxes, plus one `stores` field |
| **WP4** Measurements on the graph | 7 (machine stats), 13 phase 2 | One sampler and one probe feed the disk badge, CPU, backends and the Machine strip |
| **WP5** Writer states and counts | 8, 13 phase 3 | The same feature |
| **WP6** The events card | 13 phase 4 | Own card, own server read, own security review |
| **WP7** Top bar: Reset and consoles | 9, 10 | Both change the top bar and `openModal` in `app.js` |
| **WP8** Proof in the steps | 2 (progress in 6.2), 4 | Content edits in `app/content*.py` plus the done mark |
| **WP9** The step card | 6, 15 | Second title, colors, editor: one card in `app.js`, in three gated stages |
| **WP10** Prometheus and links to the UIs | 7 (Prometheus, links) | New components, needs Stephen's yes (rule 3) |
| **WP11** Versions | 5, 11 | 11 is a one-line change after 5 |

Idea 13 is spread over WP1, WP3, WP4, WP5, WP6 and WP10 because its five phases land in different code.

---

## Common context (every package assumes this)

- **Repo:** `/Users/stephen.hall/Code/cnpg-new`, branch `Stephen_test`. `CLAUDE.md` and `app/CLAUDE.md` hold the rules; read both first. The six rules (one provision script, one deprovision script, minimal dependencies, easy-to-change code, checks pass, docs follow) must stay true after every package.
- **Commits:** one commit per line item, message says what changed and why, plus what was run and what was not (for example "step 5.3 not run against a live cluster"). No push, no pull request, no merge to `main` unless Stephen asks. Do not write "tests pass" for a change that only ran `check.py`.
- **Checks that exist today:** `python3 app/check.py`, `python3 -m py_compile ...`, `bash -n` on the scripts, `node --check` on the three JS files (the exact commands are in `CLAUDE.md`, "Commands"). WP0 adds a render check.
- **Live cluster:** none exists right now (`kind get clusters` was empty on 2026-12-02). Provision with `./00-provision.sh` (needs Docker, `kind`, `kubectl`, `helm`, `python3`, `openssl`, and `age` until WP2 lands). Use `export KUBECONFIG="$PWD/state/kubeconfig"` in a terminal. Never read `state/kubeconfig` or `keys/`.
- **Restart rules:** `app/static/` changes need a browser reload; `app/server.py` and `app/content*.py` need `app/start.sh`.
- **Out of scope for the whole plan:** loosening `_ok_host`, the `X-Demo` header or the 127.0.0.1 bind; storing step progress on the server; a framework, bundler or CDN script on the page; any change to a sibling repo; the modern demo's workload frame, pause and settings pop-ups, disk guard, held start, remote-cluster layout.
- **Delegation:** the orchestrator directive asks for the `task-delegate` subagent, which is not available in every session. If it is missing, the main session does the work and says so in the commit message. Each package below is written to be handed over as a self-contained plan.
- **Defaults taken.** Several ideas wait for a decision from Stephen (`COMMENTS.md` Part 4). The plan assumes my recommendation for each so work can start; if Stephen answers otherwise, only the named line item changes.

| Decision | Default in this plan | Affects |
| :-- | :-- | :-- |
| Second title: one line or a sentence | One line | WP9 |
| YAML editor: file in `state/manifests/` or stdin | File in `state/manifests/` | WP9 |
| Command colors: read-only view first or overlay | Read-only view first, then Stephen reviews | WP9 |
| Writer counts | ok, failed, longest gap; no retry loop | WP5 |
| Bash console | Minimize button, not a docked drawer | WP7 |
| Reset position | Top left, with an in-page confirm | WP7 |
| Arrow colors | Legend line only | WP3 |
| Prometheus | One pod, one manifest, no Grafana | WP10 |
| RustFS and Prometheus links | A port-forward button, not a NodePort | WP10 |
| Events clock zero | Derived from the cluster (creation time of the operator Deployment) | WP6 |
| PostgreSQL 19 | Not used (no image under the tags tried) | WP11 |
| Folder for `../cnpg` | Unknown: mark the README mapping as historical until Stephen says | WP2 |

---

## Build order used by the `/get-lucky` run (2026-12-02)

WP0 (render check, before the run took over), WP1, WP2 (and the docs fix of idea 12), WP3, WP8, WP11 part 1, WP7, WP5, WP4, WP6, WP9 (stages 1 and 2), WP10 (the console link only). Not built: WP9 stage 3, WP10 Prometheus, WP11 part 2. The order differs from the suggested one below only where a package had no dependency: WP7 went before WP4 because it is a visible fix that needs no new data. Status of each idea and its commit: `Ideas for improvement.md`, "Status after the `/get-lucky` run".

## Order and dependencies

```
WP0 ─┬─ WP1 ─┬─ WP3 ─┬─ WP4 ─┬─ WP5
     │       │       │       └─ WP6
     ├─ WP2  │       └─ WP10 (needs yes)
     │       ├─ WP7
     │       ├─ WP8 ── WP9 (gated review)
     └───────┴─ WP11 (11.1 any time after WP0; 11.2 last)
```

Suggested order: **WP0, WP1, WP2, WP3, WP8, WP11 (part 1), WP4, WP5, WP6, WP7, WP9, WP10, WP11 (part 2)**. WP1 first because every later UI check is unreliable while the page can show old state. WP2, WP8 and WP11 part 1 are independent of the UI and can run in parallel with WP1 if more than one person works. WP9 is last among the UI work because it rebuilds the step card the others only read.

Effort (my estimate, not measured): WP0 S, WP1 M, WP2 S, WP3 M, WP4 M to L, WP5 M, WP6 M, WP7 M, WP8 S to M, WP9 L, WP10 M to L, WP11 M then L. Roughly 12 to 18 working days in total for one person.

---

## WP0. Test harness and a live cluster

**Objective.** A cluster to test against, a render check that runs the Live graph without a browser, and recorded snapshots to replay, so later packages are proven by something other than a look. The modern demo does the same with a recorded snapshot (`app/tests/fixtures/snapshot_replay.json`); here it also turns the stale-page bug into a test.

**Context.** I already built a throwaway version in the session scratchpad (a Node `vm` run of `util.js` and `live.js` with a stubbed DOM, three scenarios on a recorded 4-instance state); it proved the drawing logic for comment #12. It is not in the repo. Node is already assumed for `node --check`, so this adds no host dependency, but say so in README.

**Out of scope.** A browser, a framework, a test runner library, images or screenshots.

**Verification, written first.**
- `node app/tests/render_check.js` does not exist yet and must fail with "no such file".
- After the work: it exits 0 with the scenarios named below and exits 1 when `live.js` is broken on purpose (for example a typo in `podHtml`).

**Line items.**
1. Provision: `./00-provision.sh`. Done when the UI answers on :8090 and `kind get clusters` lists `cnpg-demo`.
2. Run tabs 1 and 2 until `pg-main` has 3 healthy instances; save `curl -s -H 'Host: localhost:8090' localhost:8090/api/state` to `app/tests/fixtures/state-3ready.json`. Done when the file parses and has `connected: true`. (Fixtures hold cluster data, not credentials; check before commit that no secret value is in the JSON.)
3. Scale to 4 and save a second fixture while the 4th is joining (`state-4joining.json`). Done when `clusters[0].ready` is 3 and a `join` job pod is in `pods`.
4. Move the scratchpad harness to `app/tests/render_check.js`, loading fixtures by relative path, with scenarios: 3 ready, 4 joining plus job, 4 ready plus completed job, a fenced replica, a hibernated cluster. Done when it prints one line per scenario and exits 0.
5. Add the check to the Commands block of `CLAUDE.md` and to README's developer notes. Done when `CLAUDE.md` lists the command and a clean checkout runs it.

**Overall success.** The render check is green and fails on a deliberate break. `check.py` and the syntax checks are still green.

---

## WP1. The page follows the cluster

**Objective.** Eight reports (comments #7, #10, #12, #13, #14, #19, #25, #27) show the page keeping an old picture until a step is run. Make staleness visible, make refreshes ordered, and make every step end on a fresh snapshot. The root cause was never seen, so the first item produces evidence.

**Context.** Server: `poller` rebuilds `build_state()` about every 1.5 s, `wake` is set at job start and end. `Proxy.get()` raises on anything but 403 and 404. Page: `refresh()` runs every 1200 ms, `markSteps()` re-gates only `if (e.gate && S.state.connected)`, the run handler calls `markSteps(); refresh();` using the old state first, and a click on a blocked Run does nothing. The header dot beats green all the time. Details and the console check are in `COMMENTS.md` Part 2.

**Out of scope.** The Live graph's drawing, any new data in the snapshot.

**Verification, written first.**
- A Node test for the ordering helper: two answers arrive in reverse order and the older must be dropped. It fails before the helper exists.
- `render_check.js`: a snapshot with `t` 10 s old draws the amber dot (new scenario, fails first).
- Live scenarios, each timed with a stopwatch and **without ever running a status step**: scale to 4 (2.6), run the pooler step (2.8), install Klio (7.1 to 7.5), run a Reset then 1.1 to 1.4. Each must show the right graph and an unblocked next step within 3 s. These fail today by report.
- Regression: all steps still run; a blocked step still cannot be started.

**Line items.**
1. `server.py`: log any poll failure (one line per change) and any `build_state()` over 2 s to `state/ui.log`. Done when forcing an error (stop the proxy) writes one line and `build_state` over 2 s writes its duration.
2. `util.js` and `app.js`: a sequence number on `refresh()`; an answer older than the one applied is dropped. Done when the Node ordering test passes.
3. `server.py` and `app.js`: `/api/state?fresh=1` rebuilds on the spot; the run handler asks for it when a run ends, applies it, then gates from it. Done when step 1.3's end unblocks 1.4 within one round trip (no 1.5 s wait).
4. `app.js` and `live.js`: show the age of the snapshot; the header dot is amber after 3 s and the tooltip names the age. Done when the render check's old-snapshot scenario passes.
5. `app.js`: refresh on `focus` and `visibilitychange`, and a "Refresh now" action in the Live header. Done when switching tabs back updates the picture before the next timer.
6. `app.js`: a click on a blocked Run shows the reason as a toast. Done when clicking a blocked step shows its text and runs nothing.
7. `server.py`: `Proxy.get()` retries once on 5xx and treats a missing CRD group as an empty list. Done when `build_state()` survives `kubectl delete crd` on a CNPG CRD (run on a throwaway cluster).
8. `live.js`: drop a completed join job from the graph when its instance is ready. Done when the render check's "4 ready plus completed job" shows four boxes, not five.
9. `app.js`: poll faster while a job runs (default 0.6 s) and keep 1.2 s idle; measure the server cost with `time curl` and keep the change only if `/api/state` stays under 10 ms. Done when the measurement is in the commit message.

**Overall success.** The four live scenarios pass without a status step; the render check passes; `ui.log` shows slow or failed polls. If a scenario still sticks, run the console line from `COMMENTS.md` Part 2 before touching code again and record the result.

---

## WP2. Scripts and docs that fail loudly

**Objective.** `age` stops being a hard requirement, a stray `KUBECONFIG` cannot send the server to another cluster, `reset.sh` says when a delete timed out, and the README stops pointing at a folder that does not exist (ideas 3 and 12; comments #1, #3, #7, Part 5).

**Context.** `age` is used only for the Klio encryption key (`00-provision.sh`, see `COMMENTS.md` #1, block of lines 46 to 53) while the host check dies if it is missing. `app/server.py` line 38 and `app/reset.sh` line 7 let an exported `KUBECONFIG` win; `lib.sh` line 9 already overwrites it. The operator delete in `reset.sh` ends in `>/dev/null 2>&1 && ok`. `CLAUDE.md` line 7 and `README.md` lines 5 and 28 cite `../cnpg`, which does not exist in `~/Code/`.

**Out of scope.** Running `age` in a container; Klio's key format; a new host dependency.

**Verification, written first.**
- Provisioning with `age` hidden from `PATH` currently stops at the host check (fails the "ends with the UI answering" rule). After: it prints a warning, skips the Klio key, and ends with the UI on :8090.
- `KUBECONFIG=/nonexistent python3 app/server.py` currently reads the wrong file. After: it still connects to `cnpg-demo`.
- A fake `kubectl` that sleeps beyond the timeout makes `reset.sh` print "operator delete timed out". Currently silent.
- Regression: a normal provision with `age` installed is unchanged; the Klio tab still works.

**Line items.**
1. `00-provision.sh`, README prerequisites: `age` optional; the Klio key step skipped with a warning; step 7.x text says how to create the key. Done when the first verification passes and tab 7 shows a clear blocked reason without the key.
2. `app/server.py`, `app/reset.sh`, `app/start.sh`: always use `state/kubeconfig`. Done when the second verification passes.
3. `app/reset.sh`: report operator and CRD delete timeouts and exit non-zero. Done when the third verification passes. Remember the file keeps its own list of what a demo creates (it must gain anything WP10 adds).
4. `CLAUDE.md`, `README.md`: replace `../cnpg` with the real folder if Stephen names it, otherwise mark the script-to-tab mapping as historical and drop the "do not change that folder" rule. Done when no file cites a path that does not exist.

**Overall success.** Rules 1 and 2 still hold (provision ends on :8090, re-runnable; deprovision leaves `state/` empty). `bash -n` is green on every script.

---

## WP3. Platform strip and status words

**Objective.** Operator, plugin, RustFS and Klio chips tell their state in words; the Klio box stops looking "starting" when it is healthy; the ObjectStore appears after step 1.7; the header names the cluster state; the arrow colors are explained (ideas 2, 7 and 13 phase 1; comments #9, #28, #29).

**Context.** `updatePlatformPod` in `live.js` draws only a dot and the name. The Klio box (`live.js` lines 155 to 163) is gold whenever the pod exists. The server hides the ObjectStore (`_names` is stripped in `public_state()`), and bucket names are typed in `live.js`. The modern demo's table of states: ready, starting, not ready, crash looping, terminating, no pod, old pod terminating. Comment #11: keep the chips in the existing style.

**Out of scope.** Moving the S3 box out of the cluster block; a new widget kind; Grafana or Prometheus chips (WP10).

**Verification, written first.**
- `render_check.js` scenarios that fail now: operator pending, operator not ready for 60 s, a container in `CrashLoopBackOff` with 4 restarts, a pod with `deletionTimestamp`, no pod; Klio pod not ready (dashed gold, "STARTING") and ready (solid teal).
- A snapshot with one ObjectStore `barman-store` pointing at `s3://other-bucket/` must show the chip `barman-store · other-bucket` and the cylinder label `other-bucket` (fails now: the name is hardcoded).
- Live: after step 1.7 the chip is there; during step 6.4 the new operator pod shows `starting` beside the old one, then `old pod terminating`.

**Line items.**
1. `live.js`: a pure `statusWord(pod)` and its use in `updatePlatformPod`, plus the old-pod-terminating count. Done when the five state scenarios render the right word.
2. `server.py`: expose `stores: [{name, bucket, endpoint}]` read from `spec.configuration.destinationPath` and `endpointURL`. Done when `/api/state` lists the store after 1.7 and nothing before.
3. `live.js`: one chip per store in the Platform strip; replace `barman-bucket` and `klio-bucket` text by the values read. Done when the other-bucket scenario passes.
4. `live.js`: Klio box from pod state. Done when both Klio scenarios render.
5. `live.js`: legend line "gold: archived per segment, teal: streamed continuously". Done when the legend row shows it.
6. `live.js` and `app.js`: one header chip "N/M instances ready, primary X". Done when it follows a failover in the live run.
7. `live.js`: WAL file count next to "WAL ARCHIVE" when the archiver status has it (from `arch.ok`). Done when step 3.x shows the count growing.

**Overall success.** Render check green; the Platform strip keeps its style; `check.py` green; step 1.7 and 6.4 run against a live cluster.

---

## WP4. Measurements on the graph

**Objective.** Show disk fill, client connections and CPU on each instance box, and a Machine strip for the laptop, the Docker VM and the nodes (idea 7 machine stats, idea 13 phase 2; comments #18).

**Context.** The probe SQL (`app/server.py`, `PROBE_SQL`) already returns `size` (the `app` database) and runs every 2.5 s; `st.pvcs[].size` holds the PVC size. The kubelet endpoint `kubectl get --raw /api/v1/nodes/<node>/proxy/stats/summary` answers on our cluster (node figures confirmed); the modern demo measured about 33 ms for 6 pods, samples every 5 s in a background thread because the kubelet refreshes every 10 to 15 s, and computes millicores from the delta of `usageCoreNanoSeconds` over the delta of the kubelet's timestamps. `docker info --format '{{.NCPU}} {{.MemTotal}}'` gives the VM's size. `build_state()` must not get slower (rule: a slow one makes the whole UI slow).

**Out of scope.** metrics-server; Prometheus (WP10); a disk guard that pauses writes; per-database figures beyond `app`.

**Verification, written first.**
- A new module `app/kube_stats.py` (stdlib, pure functions: parse the summary, advance the sample, parse a PVC quantity such as `1Gi`) with cases in a new `app/check_stats.py` that fail before it exists: first sample gives `None`; a counter that goes down (restart) gives `None`; a new pod uid gives `None`; same timestamp keeps the last value; `1Gi` is 1073741824.
- `render_check.js`: badge colors at 69%, 70%, 85%, 86%, and an instance box with four lines plus cpu plus backends at 4 instances (text must not overlap: compare computed positions).
- Live: with the writer running, CPU of the primary is above that of an idle replica; the Machine strip matches `docker info`.
- Cost: `time curl localhost:8090/api/state` stays under 10 ms; the sampler thread is not inside `build_state()`.

**Line items.**
1. `app/kube_stats.py` and `app/check_stats.py`, wired into the Commands block. Done when the five cases pass.
2. `server.py`: a `CpuSampler` thread every 5 s for the nodes that hold instance pods; `build_state()` only reads its last values (`cpu` per pod, `null` when unknown). Done when `/api/state` pods carry `cpu`.
3. `server.py`: add backends (`count(*)` of client backends) to `PROBE_SQL`; compute `diskPercent` per cluster (largest instance size over PVC capacity); send the thresholds (70 and 85). Done when both appear and `size` over capacity is checked by hand once.
4. `live.js`: badge, `cpu 71m` and `3 backends` on the instance box. Done when the render scenarios pass at 3 and 4 instances.
5. `server.py` and `live.js`: a Machine strip (host `os.getloadavg()`, Docker VM CPUs and memory, per node CPU and memory) read by its own 5 s poller. Done when the strip matches `docker info` and `kubectl get --raw` on a live cluster.
6. README and `CLAUDE.md` ("Where to change what"): the sampler and the strip. Done when both name the new module.

**Overall success.** The cost check holds; every measurement is simply missing, never an error, when it cannot be read; `check_stats.py` and the render check are green.

---

## WP5. Writer states and counts

**Objective.** Tab 5 shows what an outage costs the application: the app-writer pill gets a state, writes per second, failed attempts and the longest gap, and its arrow moves only while it writes (ideas 8 and 13 phase 3; comment #22).

**Context.** The writer in step 2.5 is a bash loop, one `psql` insert every 0.5 s, no retry, no counters. The server can read one pod's log through the proxy. States and rules taken from the modern demo: `connected`, `reconnecting`, `lost` after 5 s without a success; arrow green, yellow, red; moving only when the rate is above 0. The counters restart with the pod (step 2.8 restarts it), so they say "since the writer started". Comment #11: one pod, one pill, one arrow.

**Out of scope.** A retry loop in the writer, a read pod, sliders, pause buttons, the `-ro` arrows for a read pod.

**Verification, written first.**
- A Python check on the log-line parser (pure function in `app/kube_stats.py` or a sibling): `ok=120 failed=3 max_gap=4.5` parses; garbage gives `None`.
- `render_check.js`: the pill in `connected`, `reconnecting`, `lost`, and with rate 0 (arrow dashed and still).
- Live, tab 5 with the writer running: `5.2` (failover) shows failed above 0 and a gap in the range of the real failover (compare with the `kubectl logs` grep the step already prints); `5.3` (switchover) shows a gap under about 2 s; `5.4` (rolling restart) shows something between. State a number measured for each in the commit.

**Line items.**
1. Step 2.5 (`app/content.py`): the writer prints `ok= failed= max_gap=` every 5 s on its own line, and the pod label stays `app-writer`. Done when `kubectl logs deploy/app-writer --tail=3` shows the line. Run the step in the UI.
2. `server.py`: read the last counter line of the writer pod (`/api/v1/namespaces/demo/pods/<pod>/log?tailLines=...`) at most every 2 s, never inside a failing path; a missing pod gives no counters. Done when `/api/state` has `app.counters`.
3. `live.js`: the pill state, numbers and arrow rule. Done when the render scenarios pass.
4. Steps 5.2 to 5.4 (`app/content_more.py`): the `note` says what number to look at; the step output prints the counters afterwards. Done when each prints them (run all three).
5. README: tab 5 text. Done when it names the counters and their reset.

**Overall success.** The three live measurements are written in the commit; the pill is still one pod, one pill, one arrow.

---

## WP6. The events card

**Objective.** A card under the graph with the latest Kubernetes events of the `demo` namespace and the time since the demo started, so the audience sees what Kubernetes decided, in order (idea 13 phase 4). It also helps diagnose WP1 if a freeze ever recurs.

**Context.** Events come from `/api/v1/namespaces/demo/events` through the existing proxy (cost not measured). The modern demo stores a `demo_started` time in a state file; this repo stores no progress, so the zero is derived from the cluster: the creation time of the `cnpg-controller-manager` Deployment (none, so no zero, after Reset). Event text comes from the cluster and goes into markup: `textContent` or `esc()` only, never `html:` (rule: `security-review` for anything that puts cluster data into markup).

**Out of scope.** Events of other namespaces; filtering or search; persisting events.

**Verification, written first.**
- A pure function `event_rows(events, zero)` with cases that fail before it exists: elapsed in whole seconds from the zero's second, negative before it, `None` without a zero or a missing time, newest first, capped at 40.
- A hostile event message (`<img src=x onerror=...>`) renders as text (render check scenario).
- Live: run step 2.6; the card shows the join job and pod events with sensible `+MM:SS`; after Reset the zero resets.
- Cost: `/api/state` still under 10 ms (events are read by the poller, not per request).

**Line items.**
1. `app/kube_stats.py` (or `app/events.py`): `event_rows` and its cases in `app/check_stats.py`. Done when the cases pass.
2. `server.py`: read events in the poller and send `events` in the state. Done when `/api/state` carries rows with `elapsed`.
3. `live.js` and `app.css`: the card, 20 rows minimum height, scrolls beyond. Done when the render scenario with a hostile message shows plain text.
4. `security-review` of items 2 and 3. Done when it reports nothing open or each finding is fixed.
5. README: the card and how the zero is derived. Done.

**Overall success.** The card follows a live run; no markup injection; the cost check holds.

---

## WP7. Top bar: Reset and consoles

**Objective.** Reset is in the top left on every tab, offered only when there is something to reset, with a confirm that is not one Enter away; the Bash and SQL consoles can be minimized without losing the shell (ideas 9 and 10; comments #2, #5, #6).

**Context.** The Reset button is on the Intro tab only (`app.js` line 139), always enabled; `resetDemo()` finds it by `#reset-btn`, uses the browser `confirm()`, then a locked modal with `app/reset.sh` output. The consoles use `openModal` with `m.pin(true)`. The server state does not see bucket contents or secrets (`COMMENTS.md` #6).

**Out of scope.** A docked drawer; a piecewise Delete menu like the modern demo (note it as a later option); changes to what `reset.sh` deletes (WP2 item 3 only reports timeouts).

**Verification, written first.**
- `render_check.js` or a small page check: a pure function `resetState(state)` returns `disabled` for a fresh state (no clusters, backups, poolers, `app` deployment, operator, plugin, Klio) and `enabled` otherwise. Cases fail before it exists.
- Live: right after provisioning the button is disabled with the tooltip "nothing to reset yet"; after step 1.3 it is enabled.
- Live: open the Bash console, run `sleep 300 &`, minimize, work in the page, restore, `jobs` still lists it.
- The confirm dialog does not accept Enter.

**Line items.**
1. `server.py`: a `leftovers` flag in the state for what the state does not show today (any ObjectStore, `klio-*` secrets, bucket data older than the first step is not checked, so say so). Done when it is false on a fresh cluster and true after 1.7.
2. `index.html`, `app.js`, `app.css`: the button in the top bar, danger color, on every tab, removed from Intro; the in-page confirm with a red button. Done when Reset works from tab 4.
3. `app.js`: the `resetState` rule plus `leftovers`. Done when the cases pass and the live check holds.
4. `app.js`, `app.css`: Minimize for the Bash console and the SQL console, keeping the pty. Done when the third check holds.
5. README: top bar, Reset and consoles. Done.

**Overall success.** A first-time user cannot start a pointless reset; a stage user cannot wipe the demo by pressing Enter.

---

## WP8. Proof in the steps

**Objective.** Steps prove instead of claim: 4.5 prints a verdict, 6.2 shows progress while it waits, the "done" mark means one thing (ideas 2 and 4; comments #21, #25, #26).

**Context.** Step 4.5's `done` is only `healthy("pg-pitr")` and its note claims "both orders are back, to the second". Step 6.2 waits up to 900 s silently. 24 of 55 steps have a `done`; the other 31 show "ran" with the same green dot, and "ran" is lost on reload.

**Out of scope.** Inventing a `done` for steps that leave nothing in the cluster (forbidden by `app/CLAUDE.md`); a server-side store of "ran".

**Verification, written first.**
- Run 4.5 today: no `recovered_ok` line (fails). After: prints `t`. Negative test: the same query with a target one hour earlier prints `f`.
- Run 6.2 today: silent. After: a phase line at least every 10 s.
- Render: a derived step and a step with only "ran" look different (class check).

**Line items.**
1. `app/content.py` step 4.5: add `select count(*) = 2 and max(ts) <= '$TARGET' as recovered_ok from orders` and the contrast on `pg-main`; update the note. Done when the live run prints `t` and the negative test `f`.
2. `app/content_more.py` step 6.2: print the phase and the upgrade job every 10 s while waiting; time one real run and put the duration in the `note`. Done when the run shows progress and the commit states the measured time.
3. `app.js`, `base.css`: a filled green dot and "done" for derived steps, a hollow ring and "ran" for the others, a legend under each tab title. Done when both render.
4. Decide with Stephen whether read-only steps count toward the tab tick (default: only steps with `done`, as today, and the legend says so). Done when the legend text matches the rule.

**Overall success.** `check.py` green; 4.5 and 6.2 run against a live cluster; the commit says so.

---

## WP9. The step card

**Objective.** A second title under each story title, color on commands (control commands stronger than check commands, plumbing weakest), and YAML and SQL in their own editor with a clean shell box (idea 6; comments #4, #20, #30, #31). Three stages with a review gate, because the last one adds a file write to `/api/run`.

**Context.** Each card is one plain textarea. 21 of 55 steps contain a heredoc: 18 YAML and 3 SQL; five substitute shell values (4.5, 7.8, 7.9, 7.10, 7.12) and stay as they are. About 735 command lines, about 78 plumbing. The command shown must be exactly what runs. The modern demo's highlighters are 15 lines (YAML) and 30 lines (SQL, pure `sqlSegments`).

**Out of scope.** A vendored editor library; auto-format of YAML; the five substituting heredocs; changing what a command does.

**Verification, written first.**
- `check.py` extended: every step has a non-empty `what` of one line (fails first, 55 steps lack it).
- A classifier script prints every command line next to its class (control, check, plumbing); Stephen reads it. A line counted wrong is fixed or listed.
- Security cases (fail first): `/api/run` with a step id like `../x` writes nothing outside `state/manifests/`; the file name comes only from the step id and index, never from the browser; a 1 MB body is refused.
- Equivalence: for each of the 16 file-based steps, the text the old card sent equals the new command plus the file content (a diff of the two scripts).

**Line items.**
1. Stage 1, second title: add `what` to the step schema, render it under the title, write 55 one-line texts, require it in `check.py`, update `app/CLAUDE.md`. Done when `check.py` is green and every card shows it.
2. Stage 2a, colors, spike: a classifier by first words and a read-only colored view of one tab (tab 2), with a legend. Done when the line listing exists and the tab renders. **Gate: Stephen reviews the look before 2b.**
3. Stage 2b: the same on all tabs; decide read-only view or overlay on the editable box after the review. Done when all tabs render and an edited command still runs as typed.
4. Stage 3, editor spike: one YAML step (2.8) with its own editor, the file written to `state/manifests/2.8-pooler.yaml`, the command `kubectl apply -f state/manifests/2.8-pooler.yaml`. Done when step 2.8 runs and an edit in the editor changes what is applied. **Gate: Stephen and `security-review` before 3b.**
5. Stage 3b: the other 12 plain YAML steps and the 3 SQL steps; `reset.sh` clears `state/manifests/`; `99-deprovision.sh` leaves it empty with the rest of `state/`. Done when the equivalence diff is empty and Reset leaves nothing behind.
6. README, `CLAUDE.md`, `app/CLAUDE.md`: the new fields, the editor and the folder. Done.

**Overall success.** `check.py` green; the security cases pass; the diff of old and new scripts is empty; every changed step was run in the UI and the commit names the ones not run.

---

## WP10. Prometheus and links to the UIs (needs Stephen's yes)

**Objective.** Show that metrics go somewhere: one Prometheus pod scraping the instances, a chip and arrows on the graph, and buttons that open the RustFS console and Prometheus (idea 7; comments #15, #17).

**Context.** There is no Prometheus today (step 2.9 reads the exporter through the API proxy). `RUSTFS_CONSOLE_PORT` (9001) reaches the server but nothing exposes it; `kind-config.yaml` publishes only 30432. Rule 3 requires a written reason and Stephen's yes for a new dependency: here an in-cluster image, no new host tool (`helm` is already required). The image must be preloaded like `PG_IMAGES` so the demo does not pull during a talk.

**Out of scope.** Grafana and kube-prometheus-stack (a later decision); a NodePort (needs the cluster re-created); the Metrics tab tables.

**Verification, written first.**
- The step must be blocked before the operator exists (`check.py` wiring) and `REQS` must name it.
- `render_check.js`: Prometheus chip present when a pod of that kind exists; arrows from each instance.
- Live: Prometheus scrapes port 9187 of all instances (query `cnpg_collector_up` returns one series per instance); the button opens the RustFS console on localhost:9001 and the port-forward stops with `app/stop.sh` and Reset.

**Line items.**
1. Written reason and Stephen's yes in the commit message. Done when the message names both.
2. `config.env`, `app/content.py`, `00-provision.sh`: a `PROM_IMAGE` constant in the form `NAME="${NAME:-value}"` and the preload. Done when `python3 app/check.py` is green and the image is on the nodes.
3. A new step appended as 2.10 (no renumbering) that applies the manifest from `manifests/`; add it to `NEEDS`, `REQS` and `app/reset.sh`. Done when it runs and Reset removes it.
4. `server.py`, `live.js`: the pod kind, chip and arrows. Done when the render scenario passes.
5. `server.py`, `app.js`, `app/stop.sh`: a port-forward button for the RustFS console and Prometheus, shown only while the thing runs, stopped by `stop.sh` and Reset. Done when the live check passes and no `kubectl port-forward` is left after `app/stop.sh`.
6. README: the new step and buttons; the metrics story in step 2.9's `note`. Done.

**Overall success.** Rule 3 is documented, not broken; Reset and deprovision leave nothing behind.

---

## WP11. Versions

**Objective.** PostgreSQL versions live in one place, then the demo starts on 17 and upgrades to 18 with a new-feature check (ideas 5 and 11; comments #8, #23, #24).

**Context.** 16.4, 16.8 and 17.5 are typed in step 1.6, 6.1, 6.2, the Klio manifests and `PG_IMAGES` (`CLAUDE.md`, "What the code does not show"); `content.py` reads `config.env` only through lines of the form `NAME="${NAME:-value}"`. Images checked on ghcr.io on 2026-12-02: 17.11 and 18.4 exist; 19 does not under the tags tried. PostgreSQL 18 release notes mention `uuidv7()`, skip scan and `pg_upgrade` keeping optimizer statistics (page fetched, keywords found).

**Out of scope.** PostgreSQL 19; moving Klio before it is tested on 18.

**Verification, written first.**
- `check.py` gains a rule that fails today: no literal `16.4`, `16.8`, `17.5` (and after part 2, the new numbers) outside `config.env`.
- Part 1: the full demo (tabs 1 to 6) runs unchanged on the same versions through the new settings.
- Part 2: tabs 6 and 7 run end to end on the new versions, and `select uuidv7()` fails before the upgrade and works after.

**Line items.**
1. Part 1: `config.env` gets `PG_FROM_MAJOR`, `PG_FROM_MINOR`, `PG_TO_MINOR`, `PG_TO_MAJOR` (regex-visible lines); `content.py`, `content_more.py` and `server.py` build text and `PG_IMAGES` from them. Done when the new `check.py` rule passes and 1.6, 6.1 and 6.2 run unchanged.
2. Part 2, gate: test CloudNativePG 1.30.1, Barman Cloud plugin v0.15.1 and Klio v0.0.20 on 18 on a throwaway cluster. Done when each result is written down; any failure keeps that component on its current version.
3. Part 2: change the defaults (start 17, minor 17.5 to 17.11, major 17 to 18), update intro text and README. Done when tabs 6 and 7 run.
4. Part 2: a step after 6.2 (appended, no renumbering) running `select uuidv7();`, with a two-line `note` on what changed in 18. Done when it fails on 17 and works on 18.

**Overall success.** One edit changes a version everywhere; `check.py` proves no copy is left; the Upgrades and Klio tabs ran on the new versions.

---

## Overall success of the plan

1. Every package's own checks pass, and each commit says what was run and what was not.
2. The six rules of `CLAUDE.md` are true: provisioning still ends with the UI on :8090 and is re-runnable, deprovisioning leaves `state/` empty, the server is stdlib only, the page has no framework or CDN, `check.py` and the syntax checks and the render check are green, and README and the CLAUDE.md files state what is now true.
3. The stale-page scenarios of WP1 pass without running a status step.
4. Each built idea is deleted from `Ideas for improvement.md` and its comments from `COMMENTS.md` (summary rows and appendix), and the commit says so.
5. Nothing is pushed or merged to `main` unless Stephen asked.

## Risks and open points

- **No cluster today.** Provisioning pulls images and takes minutes; WP0 comes first for that reason.
- **WP1 may not fix the cause.** The root cause was never observed; item 1 exists to produce evidence. If a scenario still sticks after WP1, stop and read the log and the console check before building more UI on top.
- **Band width.** The Live band is 760 px wide and an instance box already has four lines; WP4 checks it at 4 instances.
- **Rule 3.** WP10 is the only package that adds a component; WP9's editor uses no library.
- **Not verified:** the cost of reading events and the writer log per poll; that `size` of the `app` database is enough for the disk badge; how the kubelet summary behaves across pod restarts in kind; compatibility of the operator, the Barman plugin and Klio with PostgreSQL 18.
