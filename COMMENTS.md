# CloudNativePG Studio: review notes

Written for the developer of this repo. These are Stephen's comments from the first full run of the demo (2026-12-01 and 2026-12-02), each checked against the code, and sorted so you can see what to keep, what hurts most, what to build next and what to borrow from the neighbouring repos.

**Status:** nothing here is implemented, committed or pushed. Every fix is a proposal.

**How to read it:**

- Part 1 to 5 are the guide (about 5 minutes). The detail is in the appendix, one section per comment, numbered `#1` to `#41` (the numbers are used everywhere, so they stay stable).
- **verified** means read in the code or run on this machine on 2026-12-02. **not verified** means a reading of the code or a guess, and says so.
- Effort labels (S, M, L) are my estimates, not measured. S is under an hour, M is a few hours, L is a day or more.
- When a comment is resolved: delete its detail section and its row in the tables, and say so in the commit message (rule from `CLAUDE.md`).

| Part | Content |
| :-- | :-- |
| 1 | What is good: keep it |
| 2 | The main problem: the page shows old state |
| 3 | The improvements suggested, with effort and a recommended order |
| 4 | Decisions needed from Stephen |
| 5 | Remarks on the other repos and folders |
| Appendix | The full detail of every comment, #1 to #41 |

---

## 1. What is good: keep it

Treat these as design goals. A fix for something else must not remove them.

| What | Why it works | Source |
| :-- | :-- | :-- |
| **The app-writer**: one small Deployment, one pill on the graph, one arrow that follows the host it really uses (to `-rw`, or through the pooler) | Simple enough to explain in one sentence, and it is the witness during failover, upgrade and restore | #11 |
| **The Platform strip**: one chip per platform pod (operator, Barman plugin, RustFS, Klio) | Shows what was installed, in the order it was installed. New platform things (the ObjectStore, Prometheus) should be a chip of the same style, not a new kind of widget | #11 |
| **The command is visible and editable in every card**, and the steps end with a command that shows the consequence | It teaches the commands, not only the feature. "How do I check it" is part of the lesson | #16 |
| **Documentation links at the bottom of each tab** | Lets the audience go deeper | #16 |
| **The story line in the step titles** ("Oops", "Create something worth recovering") | Gives the demo a narrative | #16, #20 |
| **Numbered steps** (`2.8`, `4.5`) | Easy to refer to. They are also the ids in `NEEDS`, `REQS` and `check.py`, so they stay stable | #16 |

**Verified good in the code** (not Stephen's opinion, my check):

- The server is healthy and fast: a snapshot every 1.5 s, `/api/state` answers in about 2 ms (#10).
- The blocking rules (`NEEDS`, `REQS`) give the right answer on the real state and on hand-built states (#7, #10).
- The drawing logic in `live.js` is correct: I ran it headlessly on the real 4-instance state and on two synthetic states, and it drew the right boxes (#12). This proves the logic, not the look (no CSS, no timers).
- The security checks in `class H` (`_ok_host`, `X-Demo`, 127.0.0.1) are intact. Nothing proposed below loosens them.
- `python3 app/check.py` checks the step wiring: 7 tabs, 55 steps, OK.

---

## 2. The main problem: the page shows old state

**One problem, eight reports.** The page (steps greyed out, Live graph) stops following the cluster until something forces a refresh. Running any step, even a read-only one such as `kubectl cnpg status`, makes it current again. The server data was right every time I looked.

| # | Where | What Stephen saw | What unstuck it |
| :-- | :-- | :-- | :-- |
| #7 | After Reset, step 1.3 | 1.4 and everything after it stayed grey | Re-running 1.3 |
| #10 | After step 1.7 | 2.1 stayed grey | Re-running 1.7 |
| #12 | Step 2.6, scale out to 4 | Graph stuck on "4th node joining" while `cnpg status` said ready | Running the status step |
| #13 | Any time | Graph waits for `cnpg status` to refresh | Running the status step |
| #14 | Step 2.8 | Arrow from app-writer does not go to the pooler | Running 2.8 twice |
| #19 | Any time | Same as #13, again | Running the status step |
| #25 | Step 6.2 (major upgrade) | Graph does not update by itself during a long step | Not reported |
| #27 | Tab 7 (Klio) | Each step needs `cnpg status` before the next one is active | Running the status step |

Related, possibly the same cause (not confirmed): #3, the Live panel was empty after Platform and Cluster.

### What is verified

- The server snapshot is fresh and correct every time I checked (#7, #10, #12).
- The blocking rules and the drawing logic are correct (see Part 1).
- A run adds two things the normal timers do not: the server's `wake.set()` at the start and end of a job, and the page's `markSteps(); refresh();` when the run ends. That extra refresh works. The normal timers (server 1.5 s, page 1.2 s) ran on time when I measured an idle server.

### What is not verified

**The root cause.** I never saw the page in the stuck state. A browser inspection was declined, and I could not reproduce it from outside. Everything below is a suspect, not a finding.

### Suspects

| Side | Suspect | Evidence |
| :-- | :-- | :-- |
| Page | Refreshes are not ordered: the post-run `refresh()` and the timer overlap, the last answer wins (`S.state = await api(...)`, no sequence number) | In the code (#10). Heals on the next poll, so alone it does not explain a long stall |
| Page | A background tab is throttled by the browser (timers drop to about once a second, then about once a minute) | Plausible if the demo window sat behind a terminal. Not tested |
| Page | The page keeps the last answer when a poll fails (`if (e.gate && S.state.connected)`) and never shows its age | In the code (#7, #10) |
| Server | `Proxy.get()` treats only 403 and 404 as "empty list" and raises on anything else, so a CRD group being re-created (after Reset or the operator install) fails the whole `build_state()` | In the code (#7). Not proven to happen |
| Server | `build_state()` (about 15 API reads plus `kubectl exec` probes) is slow while pods are created, removed or the primary is offline (scale-out, 6.2) | Candidate. Never measured |
| Both | A failed poll leaves no trace: nothing is written to `state/ui.log`, and the header dot beats green even when the data is old | In the code (#7, #12) |

### Find the cause next time it freezes (before running any step)

In the browser console:

```js
fetch("/api/state").then(r => r.json()).then(d => console.log("server t", d.t, "page t", S.state.t, "now", Date.now() / 1000, "server ready", d.clusters[0] && d.clusters[0].ready, "page ready", S.state.clusters[0] && S.state.clusters[0].ready))
```

- Server `t` recent, page `t` old: the page stopped applying updates (front end).
- Both old: the server poller is stuck (server).
- Both recent but `ready` differs: the drawing is wrong (`live.js`).

### Fixes, in the order I would do them

1. **Make it visible first** (S): log poll failures and any `build_state()` over 2 s to `state/ui.log` (one line per change), and make the Live header dot show data age (amber after 3 s). These give the evidence the next report needs.
2. **Order the refreshes** (S): number each `refresh()` and drop an answer older than the one already applied. After a run ends, ask for a fresh snapshot (`/api/state?fresh=1`) and gate from that, not from the state held before the run.
3. **Refresh on `focus` and `visibilitychange`**, and add a "Refresh now" action (S).
4. **A click on a blocked Run shows the reason** instead of doing nothing (S). The reasons exist and are only a hover tooltip today.
5. **Harden the server** (S to M): `Proxy.get()` retries once on 5xx and treats a missing CRD group as empty; `app/reset.sh` reports when the operator or CRD deletion times out (it is silent today).
6. **Drop a completed join job from the graph** as soon as its instance is ready, not after two minutes (S, #12).

**Recommendation:** do 1, run the console line above the next time it freezes, then pick the fix that matches the answer. 2 to 4 are worth doing regardless.

---

## 3. The improvements suggested

Grouped by area. "Needs decision" points to Part 4.

### A. Reliability and setup

| # | Improvement | Effort | Recommendation | Needs decision |
| :-- | :-- | :-- | :-- | :-- |
| #1 | `age` is a hard host requirement, but only Klio tab 07 (optional) uses it. Make it optional, or generate the key without a host install | S | Make it optional now; a visible key step in tab 7 later. Not verified: whether Klio accepts a non-Age key format | No |
| #3 | An exported `KUBECONFIG` overrides `state/kubeconfig` when the server is started by hand (`app/server.py` line 38). On this machine the shell has one exported, pointing at another project | S | Ignore the inherited variable, use `state/kubeconfig` (also in `app/reset.sh`) | No |
| #6 | Reset is always enabled, even right after provisioning, where it costs about two minutes and an image pull for nothing | S | Enable it only when the cluster holds something the demo created. Caveat: bucket data and secrets are not in the state | No |

### B. The Live graph

| # | Improvement | Effort | Recommendation | Needs decision |
| :-- | :-- | :-- | :-- | :-- |
| #28 | The Klio server box is gold as soon as the pod exists, healthy or not (`live.js` 155-163). Gold also means "starting" elsewhere. I checked: the pod was ready and the dot green | S | Drive the box from the pod state like the PostgreSQL pods | No |
| #29 | The Klio arrow is teal, the Barman arrow dark gold. It is deliberate (different mechanism) but not necessary for the picture | S or M | Legend line now ("gold: per segment, teal: continuous"); different line styles later | Yes |
| #9 | After step 1.7 the ObjectStore does not appear. The graph draws the S3 box only inside a cluster, and the server hides the stores (`_names` is stripped). Bucket names are typed into `live.js` | S to M | Send `stores` with the bucket read from the resource, and add a chip in the Platform strip | No |
| #15 | There is no Prometheus in the demo (verified). Step 2.9 reads the exporter through the API proxy | M | One Prometheus pod and one manifest, shown as a chip with arrows from the instances. Kube-prometheus-stack only if Grafana is wanted | Yes |
| #17 | The RustFS console port is defined but nothing exposes it. No Grafana | S to M | A port-forward button in the Platform panel, shown only when the thing runs | Yes |
| #18 | No machine stats. Available without a new dependency: `docker info` (VM CPUs and memory, 18 cpus and 16.8 GB here) and the kubelet `stats/summary` per node (answered here) | M | A "Machine" strip, read by its own slower poller (5 s), never inside `build_state()` | No |
| #22 | Tab 5 shows no count of failed or retried transactions. The writer is a bash loop with no retry | M | Writer prints `ok= failed= max_gap=` every 5 s, the server reads the last log line, the graph shows two numbers. See Part 5 for the reference implementation | Yes |
| #32 | The laptop and Docker VM chips sit in the Platform frame (`machineChips`, `updateInfoChip` in `live.js`, drawn as chips in the Platform strip). Stephen wants them in the footer of the demo window | S | Move them to a footer bar of the page; the data (`machine` in `/api/state`) stays | No |
| #33 | The app-writer and the pooler are pills (`pill()` in `live.js`, lines 180-184), not pods like the instances. Stephen wants them drawn as pods like in the modern demo, with a state. There is no reader in this demo (verified: no `app-reader` in `app/content*.py` or `app/server.py`) | M | Draw them with the pod box (name, state word, dot); a reader needs a new step first | No |
| #34 | The client side of the graph is a row: writer, pooler, then the services. Stephen wants one vertical stack: app writer and/or reader, pooler, service rw, ro, r | M | Rework the left column of the cluster graph; one change with #33 | No |
| #35 | Backups are a table under the graph (`bks`, last 10 of all clusters). Stephen wants them shown in the object store, like the modern demo | M | The object-store box lists its base backups (and WAL size); the table goes or stays as a detail. Same as idea 13 rank 6 | No |
| #36 | In a restore, the arrow runs from the restore cluster's own S3 cylinder to the recovery pod (`live.js` 235-241). It looks as if the new cluster has its own store. It should show that the data comes from the backups of `pg-main`, in the same bucket | S to M | Label the store with the source cluster and bucket, and draw the arrow from the source's backups | No |
| #37 | Stephen wants a small AI helper that answers questions about the commands to inspect the cluster, usable in the Bash console, either through an existing account that is connected or embedded | L | Needs his decision: a new dependency, remote service, cost and privacy (rule 3) | Yes |
| #38 | Stephen wants a tab next to "Kubernetes events" with the log of the app writer and reader, with KPIs (retried and failed transaction counts from the last logged event) and, at the top, the total retries, failures and time disconnected | M | The writer already prints `ok failed down gap max` (idea 8); retries and the reader do not exist yet | Yes |
| #39 | The Live graph does not show namespaces. Pods of the PostgreSQL clusters (`demo`), the Klio server (`klio`), RustFS (`default`) and the operator sit in one picture. Stephen wants the namespace of the main cluster always drawn as a frame around its pods, the other namespaces as small boxes in the Platform frame, opened onto the diagram by a click on the label, with an icon to minimize back or hide | M to L | Build with idea 16 (same layout code) | Yes (see idea 20) |
| #40 | Expand only zooms the Live graph: the drawing stays 760 units wide and is scaled up (max 1100 px). Stephen wants the nodes to keep their size, the diagram to gain space for more nodes and to rearrange, and the option to open it in a separate window | M to L | Draw the graph for the width it has; build with ideas 16 and 20 (same layout code) | Yes (see idea 21) |
| #41 | Reset the demo is all or nothing (`app/reset.sh`, about 2 minutes). Stephen wants a drop-down on it to reset several tabs, 01 Platform, 02 Cluster and so on | M | Reset back to the start of a chosen tab; build on idea 9 | Yes (see idea 22) |
| #25 | Step 6.2 waits silently for up to 15 minutes, and the primary being offline blanks the probe numbers | S | Print the cluster phase and the upgrade job every 10 s in the step output; time a real run and say it in the note | No |

### C. Step cards and authoring

| # | Improvement | Effort | Recommendation | Needs decision |
| :-- | :-- | :-- | :-- | :-- |
| #26 | The "done" mark means two things: 24 of 55 steps have a `done` (derived from the cluster, survives reload), the other 31 show "ran" (page memory, lost on reload) with the same green dot | S | Make the two look different on purpose, with a legend | No |
| #21 | Step 4.5 claims "both orders are back, to the second" but nothing checks it | S | Print `recovered_ok` from a query (`count(*) = 2 and max(ts) <= target`); keep `done` as is | No |
| #20 | A title is hard to translate into what the step does technically | M | An optional one-line `what` field under the story title; 55 short texts to write | Yes (one line or a sentence) |
| #4, #30 | YAML and SQL sit in the command box as heredocs (21 of 55 steps: 18 YAML, 3 SQL). Wanted: their own editable window with color, and a shell box without `EOF` | L | Split the heredoc out, hand-written highlighter. Keep the "what you see is what runs" rule by having the editor save `state/manifests/<id>.yaml` and the command run `kubectl apply -f` on it. Needs `security-review`. Leave the 5 substituting heredocs (4.5, 7.8, 7.9, 7.10, 7.12) alone | Yes |
| #31 | No color on commands. Wanted: control commands more visible than the check commands, plumbing (`echo`, `sleep`, loops) the weakest | M to L | Classifier by first words (about 735 lines to test it against), start with a read-only colored view of one tab | Yes |

### D. Layout

| # | Improvement | Effort | Recommendation | Needs decision |
| :-- | :-- | :-- | :-- | :-- |
| #2 | The Bash console is a locked modal and hides the step cards | S or M | A Minimize button first; a docked bottom drawer if you want to type and watch the graph together | Yes |
| #5 | Move Reset to the top left, visible on every tab | S | Do it together with #6, and replace the browser `confirm()` by a small in-page dialog that needs a click on a red button | Yes |

### E. Versions

| # | Improvement | Effort | Recommendation | Needs decision |
| :-- | :-- | :-- | :-- | :-- |
| #8 | The demo starts on PostgreSQL 16 and the pins (16.4, 16.8, 17.5) are old minors. The versions are typed in 4+ places | M | Make the versions settings in `config.env` first | No |
| #23 | Start on 17, minor update 17.5 to 17.11, major to 18 | L | After #8. 17.11 and 18.4 exist on ghcr.io (checked) | Yes |
| #24 | Major upgrade to 18 or 19, with a new-feature check (for example `select uuidv7()`) | L | 18 is possible (image exists). 19 is not: no image under the tags I tried, and I did not check CloudNativePG 1.30.1 support. Not verified: CloudNativePG, Barman plugin and Klio compatibility with 18 | Yes |

### Suggested order of work

1. **Stale-page bug, step 1 of Part 2** (make it visible), then the console line.
2. **Quick wins, each S:** #28, #26, #21, #3, #1, the #29 legend line, #25 progress output.
3. **#8** (versions in `config.env`): it makes #23 and #24 a one-line change.
4. **The step card rework together:** #4/#30 (editor), #31 (colors), #20 (second title). They all change the card in `app/static/app.js`.
5. **The Live graph additions together:** #9, #15, #17, #18, #22 (they share the Platform strip and `build_state()`).
6. **#23 and #24** only after the compatibility points are tested.

Dependencies to respect: #30 needs #4; #5 needs #6; #15, #17 and #18 overlap (Grafana, Prometheus); #23 needs #8 and #24; rule 3 of `CLAUDE.md` (no new dependency without a written reason and a yes) applies to #15, #31 and any editor library.

---

## 4. Decisions needed from Stephen

1. **#15** Prometheus: one pod only, or the full stack with Grafana?
2. **#17** Links to RustFS and Grafana: a port-forward button, or a permanent NodePort (needs the cluster re-created)?
3. **#20** Second title: one line or a sentence?
4. **#4/#30** The YAML editor: file in `state/manifests/` (clean command, adds a file write to `/api/run`), or stdin? Leave the 5 substituting heredocs alone?
5. **#31** Command colors: read-only colored view first, or the overlay on the editable box straight away?
6. **#22** Availability counts: keep it to ok, failed and longest gap, or add a real retry to the writer?
7. **#2** Bash console: Minimize button, or a docked drawer?
8. **#5** Reset position: top left, with a stronger confirm?
9. **#29** Arrow colors: legend only, or different line styles for Barman and Klio?
10. **#23/#24** Move to 17 then 18? And **which folder is the original `../cnpg` demo** (Part 5)?
11. **#37** The AI helper in the console: **decided 2026-12-03, option b (an API key)**, read from Stephen's answer "q1. b"; if he meant the local `claude` CLI, change it. The key must not go in the tracked `config.env`: see idea 18.
12. **#38** The workload log tab: add a real retry to the writer and a reader pod, or log failures only?

---

## 5. Remarks on the other repos and folders

Checked on 2026-12-02 by listing and reading the README and docs headers. I did not read the code of the other repos unless I say so.

**`../cnpg` does not exist (verified).** `CLAUDE.md` and `README.md` of this repo say the original script-driven demo lives in the sibling folder `../cnpg` and map its numbered scripts to the tabs. `~/Code/` has no `cnpg` folder. The nearest are `demo_cnpg_kind` (numbered folders `00-kind` to `09-failure-demo`), `demo_cpng`, `cnpg-playground` and `se-demos-k8s-cnpg-modern`. I found no `dashboard_install.sh` anywhere in `~/Code/`, which the README names. So the README's script-to-tab mapping points at something I cannot read, and the line "Do not change that folder" in `CLAUDE.md` protects nothing. Stephen: say which folder it was, then fix the paths in both files (rule 6).

**`se-demos-k8s-cnpg-modern` is the "modern demo" Stephen refers to, and it already solves some of these comments.**

- **Origin of `CLAUDE.md.old`:** it has the structure that `CLAUDE.md.old` describes (docker-compose with k3s, `app/demo/`, `app/tests/`, `version.md`, `plans/`, `Ideas for improvement.md`, `Known issues.md`, `README_DEV.md`). I did not diff the files. This repo is the earlier kind-based Studio. Bringing over more of that (tests, `version.md`, plans, PR per feature) is a new feature, not a doc fix (memory note).
- **#22, availability counts:** it has a workload generator, `app/demo/workload/generator.py`: a write pod and a read pod, arrival schedules, a retry runner, a ledger, an order counter, the states `reconnecting` and `lost`, stats over `GET /stats`, and a rule that a COMMIT that raised leaves the order "in doubt". It is tested with a fake clock and a fake database. This is the reference for what "retried" and "failed" should mean. It is far heavier than a bash loop, so copy the idea (count ok, failed, in doubt, show the gap) and not the generator. Read in its docs only, not in the code.
- **#21, PITR proof:** its recovery step inserts 1,000 "important orders" with reserved negative ids, notes the time, and proves the recovery with exact numbers (`reserved_orders_recovered` 1,000 and `reserved_orders_on_source` 0). The totals of the live workload are shown, never compared, because the source keeps moving. That is a stronger proof than the `recovered_ok` query in #21, and a model for it.
- **A lesson for #28 and #29 (colors):** its `Ideas for improvement.md` records that the page flashed red after every switchover (`reconnecting` for 5 to 8 s, `lost` for the last 1 to 2 s, 0 failed orders), and that a viewer reads red as a fault even when the behaviour is accurate. Use color to say "fault" only when it is one.
- **A lesson for the stale-page bug:** the same repo keeps a `Known issues.md` and a `version.md` (the latter states that a "not verified" item is never dropped until someone verifies it; I read that in `version.md`, not in `Known issues.md`). The comments here follow the same habit. This repo has no known-issues file; #7 to #27 would be its first entries if you want one.

**Other projects in `~/Code/` that touch this repo:**

- **KUBECONFIG leak (#3):** the shell I worked in exports `KUBECONFIG` pointing at `se-demos-k8s-cnpg-modern/kubeconfig`. A hand-started `python3 app/server.py` would read that cluster, not `cnpg-demo`.
- **Name and port clashes (#3):** `demo_cnpg_kind` and the modern demo run their own clusters next to this one and can hold the same kind name or ports (the modern demo uses :8095 per the memory note; this one :8090 and the kind name `cnpg-demo`).
- **`pg_availability_tester`** (`pg5.py`, by EDB's Piotr Kołodziej): a script that polls read and write availability and shows a color-coded status. A light reference for #22. Header read only.
- **`CNPG_watcher`** (`cnpg-watch.sh`, with screenshots of a failover): a terminal watcher of the cluster during failover. A light reference for #22 and #12. Header read only.
- **`cnpg-playground`:** not looked at. It may hold a Prometheus and Grafana setup for #15 and #17. Not verified.

**Sharing code between repos:** none today and I would keep it that way. Rule 3 (stdlib server, no framework or CDN on the page) rules out importing from the docker-compose variant. Copy ideas, cite the source repo and file in the commit message.

---

## Appendix: the detail of every comment

One section per comment, in the order they were reported (newest at the bottom). Each has the findings from the code, the options and a recommendation. The summary above is derived from these.

## 1. Why a dependency on age (`brew install age`)? (2026-12-01)

**Findings (verified in the code):**

- `age` is used in one place: `00-provision.sh` lines 46-53. It makes an Age key pair (`age-keygen`) and encrypts a random 32-byte key to it (`age -e`). The two files land in `keys/` and become the secrets `klio-encryption-key-age` and `klio-age-identity` in namespace `klio`.
- Only the Klio tab uses them: the Tier 2 (S3) copy is encrypted with this key, and `app/content_more.py` references both secrets in the Klio server and restore configs (lines 268-274, 574-575).
- The host check on line 10 is `die "age is required"`, so provisioning stops for everyone, including people who never open the Klio tab (tab 07 is marked optional in the README).
- This also adds a host dependency beyond Docker, which sits badly with the minimal-dependencies rule in `CLAUDE.md`.

**Options, not yet decided:**

1. Make `age` optional: skip the Klio key step with a warning when it is missing, and let step 7.x say how to create the key. Smallest change, still needs `age` for Klio.
2. Generate the key pair without a host install, by running `age` in a one-off container through Docker (already required) or in a Kubernetes Job. Removes the host dependency. The image to use and its behaviour on Apple Silicon are not checked yet.
3. Create the key as a visible step in the Klio tab, so the audience sees where the encryption key comes from. Fits the "you install it live" story of the demo.

**Not verified:** whether Klio accepts an encryption key format other than Age. Check the Klio docs for the pinned version (`KLIO_VERSION` in `config.env`) before dropping Age.

**Recommendation:** option 1 now (it removes the hard stop), option 3 later if the Klio story wants it.

## 2. The Bash console blocks the screen, so the commands of the demo are not visible (2026-12-02)

**Findings (verified in the code, not yet seen in a browser):**

- The console is a modal. `.modal-back` in `app/static/app.css` (line 179) is `position: fixed; inset: 0; z-index: 60` with a dark backdrop, so the step cards and the Live panel are hidden while it is open.
- `openBashConsole()` in `app/static/app.js` calls `m.pin(true)`: Escape and a click on the backdrop do not close it. Only the x or typing `exit` does. The terminal is 62vh high and up to 1100px wide.
- The shell uses the demo's own kubeconfig (`Term` in `app/server.py` passes `ENV`), so it is the right shell for the demo. The problem is only where it is drawn.

**Options, not yet decided:**

1. Dock it instead of a modal: a bottom drawer (about 30% of the height) that the page content scrolls above, with a drag handle to resize and a minimize button. The step commands stay visible. Largest change, best fit for a live demo.
2. Keep the modal but add a Minimize button that collapses it to a bar at the bottom and keeps the shell alive. Small change.
3. Put the console in the right column in place of the Live panel, with the existing "Live cluster" toggle switching between them. Small change, but then the Live graph is hidden while you type.

**Recommendation:** option 2 first (it is cheap and keeps the shell session), option 1 if you want to type and watch the graph at once. The SQL console uses the same `openModal`, so it would need the same treatment or be left as is.

## 3. The Live cluster shows nothing after running Platform and Cluster; where is the kind cluster attached? (2026-12-02)

**You do not attach it by hand.** The server reads the cluster through a private kubeconfig, `state/kubeconfig`, which `00-provision.sh` writes (`kind export kubeconfig`). The cluster name is `KIND_CLUSTER` in `config.env` (`cnpg-demo`). The top bar shows a pill `kind cluster unreachable` when the server cannot read it.

**What I found on this machine right now:**

- The server on :8090 is up and connected: `/api/state` returns 5 nodes, 6 pods (operator, Barman plugin, RustFS, `pg-main-1..3`) and the cluster `pg-main` healthy, 3 of 3 ready.
- So the data is there. If the panel looks empty in your browser, the cause is on the page side or in which server you are talking to, not a missing attachment.

**Likely causes, in the order I would check (none confirmed in your browser):**

1. **The panel is hidden.** The "Live cluster" button in the top bar toggles it and the choice is remembered in `localStorage`. Click it. Below a window width of 1060px the panel is not on the right: it moves under the steps (`app.css` line 347), so it looks missing. Widen the window or scroll down.
2. **The server uses the wrong kubeconfig.** `app/server.py` line 38 is `KUBECONFIG = os.environ.get("KUBECONFIG") or state/kubeconfig`, so an exported `KUBECONFIG` wins. In the shell I am running in, `KUBECONFIG` is exported and points at another project (`se-demos-k8s-cnpg-modern/kubeconfig`). `00-provision.sh` and `app/start.sh` are safe because `lib.sh` overwrites it, but `python3 app/server.py` started by hand in such a shell reads the other cluster and the panel stays empty or red. Start the UI only with `app/start.sh`.
3. **Another demo is using the ports.** A cluster from another project (`demo_cnpg_kind`, `se-demos-k8s-cnpg-modern` and others sit next to this one in `~/Code/`) can hold :8090 or the kind name `cnpg-demo`.

**Check (read only):** `KUBECONFIG=state/kubeconfig kubectl get nodes` should list `cnpg-demo-*` nodes, and `curl -s -H 'Host: localhost:8090' localhost:8090/api/state` should show `"connected": true`. If both work and the page is still empty, send the pill text from the top bar and a screenshot, since I have not seen the page.

**Possible fix, not made:** make `server.py` ignore an inherited `KUBECONFIG` and always use `state/kubeconfig` (or require an explicit `DEMO_KUBECONFIG`), so a stray shell variable cannot point the demo at another cluster. This also touches `app/reset.sh`, which has the same `${KUBECONFIG:-...}` pattern.

## 4. YAML and SQL sit inline in the command box; give them a separate editor with color and formatting (2026-12-02)

**Findings (verified in the code):**

- Every step's `cmd` is one plain `<textarea class="cmd">` (`stepCard()` in `app/static/app.js`, style at `app.css` line 208). Manifests and SQL are heredocs inside that bash text, for example `kubectl apply -f - <<'EOF' ... EOF` and `kubectl cnpg psql ... -c "..."`. I count 22 lines with a heredoc marker across `app/content.py` and `app/content_more.py`, and 26 lines that apply a manifest from stdin or pass SQL with `psql -c`.
- There is no syntax highlighting anywhere. The page has no editor library (only xterm is vendored, for the Bash console), and `CLAUDE.md` rule 3 forbids a framework, bundler or CDN script on the page without a written reason and your yes.
- The SQL console (`openSqlConsole`, `textarea.sql`) is plain too.

**Constraint to keep:** what the card shows must be exactly what runs. Any editor has to produce the same bash text that `/api/run` executes, and Reset must still restore the original.

**Options, not yet decided:**

1. **Split the heredoc out of the command.** When a `cmd` contains `<<'EOF' ... EOF`, the card shows two parts: the shell lines in the small box, and the YAML or SQL body in its own editor below it, labelled with its language. On Run, the two parts are joined back into the same bash text. No new dependency if the highlighting is written by hand (below). Most work, best result.
2. **Highlight in place with a hand-written overlay.** Keep one textarea, put a transparent copy on top of a `<pre>` that holds colored spans (a tokenizer of about 100 lines for bash, YAML and SQL, no library). Smallest change and no dependency, but colors for a heredoc body need the tokenizer to know where the heredoc starts and ends, and long lines and scrolling need care.
3. **Vendor an editor library** (CodeMirror 6 or similar) like xterm is vendored. Best editing (indent, folding, real YAML mode), but it needs a built bundle committed under `app/static/vendor/`, adds hundreds of KB, and needs your explicit yes under rule 3. Not checked: the bundle size and whether a no-build version exists.
4. **A "Edit YAML" button that opens a modal editor** for the body. Simplest to build on the existing `openModal`, but it hides the manifest again and makes the audience click, which is the opposite of what you want on stage.

**Recommendation:** option 1 with a hand-written highlighter (YAML keys, strings, comments, numbers; SQL keywords). It keeps the page dependency-free and gives the separate editor you asked for. Option 3 only if you want real editing features.

**Also add:** a read-only "formatted" pretty-print is not possible for YAML without a parser, so "formatting" here means color, indentation and line numbers, not auto-reformat. Say if you meant more.

## 5. Put Reset the demo in the top left corner of the app (2026-12-02)

**Findings (verified in the code):**

- The button is on the Intro tab only: `h("button", { class: "btn", id: "reset-btn", onclick: resetDemo }, "Reset the demo")` at `app/static/app.js` line 139. From any other tab you have to go back to Intro first.
- The top bar (`app/static/index.html`) has the brand on the left (logo, separator, "CloudNativePG Studio") and the pills, Live cluster, SQL Console and Bash Console buttons on the right.
- `resetDemo()` finds the button by `$("#reset-btn")` and changes its label while it runs ("Resetting…"), so the button and its id must exist on every tab once it is moved. It already asks `confirm()` first, then opens a locked modal with the output of `app/reset.sh`.

**Proposal:** move the button into the top bar, left of the brand or right after the name, styled as a danger button (coral), visible on every tab, and remove it from the Intro page. Keep the confirm dialog.

**Risk to weigh:** the top left is where the eye lands first, and Reset deletes every cluster, backup and operator (about 2 minutes to get back). The confirm dialog is the only guard, and it is the browser's plain `confirm()`. If you click fast on stage, that is one Enter away from a wiped demo. Options: keep the confirm, or replace it with a small in-page dialog that says what will be removed and needs a click on a red button, not Enter.

**Not changed:** nothing yet. Small change (about 10 lines in `index.html`, `app.js`, `app.css`), no server change.

## 6. Why is Reset the demo offered the first time you run the demo? (2026-12-02)

**Findings (verified in the code):**

- Nothing gates it. The button (`app/static/app.js` line 139) is always rendered and always enabled, and `resetDemo()` never looks at the live state. Right after `00-provision.sh` there is nothing to reset, and a click still runs the whole of `app/reset.sh`.
- On a fresh platform that run deletes objects that do not exist (each `kubectl delete` ends in `--ignore-not-found`, so it is harmless), then starts the `empty-buckets` Job, which pulls `amazon/aws-cli` and empties two buckets that are already empty. That is the slow part of the "about two minutes".
- I found no stated reason in the code or README. The repository's first commit introduced the button together with the Intro page and nothing explains it, so I cannot say it was a deliberate choice. The likely reason is that the Intro page was the one place for "this environment" and Reset was put there for the next run of the demo, not for the first.

**Your point is right:** on first use the button offers an action with nothing to act on, and a click costs about two minutes and an image pull for no result.

**Proposal:** derive it from the live state, like `done` is derived. Enable Reset only when the cluster holds something the demo created (any CloudNativePG `Cluster`, backup, pooler or deployment in `demo`, or the operator, the Barman Cloud plugin or the Klio operator installed). Otherwise show it disabled, with the hover text "nothing to reset yet", the same way blocked steps grey out Run. This needs no new server data: `S.state.clusters`, `S.state.backups`, `S.state.ops` and `S.state.servers` are already in `/api/state`.

**Caveats:**

- The state does not see everything Reset removes: S3 bucket contents, secrets such as `klio-server-tls`, certificates and PVCs are not in `/api/state`. A demo that only left bucket data or leftover secrets behind would show Reset as disabled. Either add a cheap "dirty" flag to `build_state()` for those, or accept that a half-removed demo needs `./99-deprovision.sh && ./00-provision.sh`.
- It interacts with comment 5. If the button moves to the top bar, a disabled state is more important there, because the button is visible on every tab from the first minute.

**Not changed:** nothing yet.

## 7. After Reset, steps 1.1 to 1.3 ran, but 1.4 and everything after it stayed greyed out; re-running 1.3 unstuck the demo (2026-12-02)

**What happened (your report):** after Reset the demo you ran 1.1, 1.2 and 1.3. 1.3 finished successfully, but 1.4 and all later steps kept a greyed-out Run button. Running 1.3 a second time cleared it.

**What I could and could not check:**

- I looked after you had re-run 1.3, so I never saw the stuck state. At that moment the server was healthy: `/api/state` had `connected: true`, `ops.cnpg: true`, `done` for 1.1 and 1.3, and `blocked` listed **no** reason for 1.4, 1.5 and 1.6 (only 1.7 and later were blocked, because the Barman Cloud plugin was not installed yet). I also built the state "operator installed, nothing else" by hand and `evaluate_blocked()` gave the same answer. So the blocking rules in `app/content.py` are right: 1.4 only needs the operator (`REQS["cnpg"]`, the deployment `cnpg-system/cnpg-controller-manager` having one available replica).
- I tried to read the page itself (Run button classes and console errors) in a browser and you stopped that, so I have not seen what the page held. Nothing below is confirmed.

**Most likely: the page kept an old answer.** The grey state is set by `markSteps()` in `app/static/app.js`, which re-gates only `if (S.state.connected)` and otherwise keeps "the last answer". The last answer from before 1.3 said "operator not installed". If the page's poll failed for a while after 1.3, or the server's did, 1.4+ stay grey until a poll succeeds again. Re-running 1.3 re-triggered `refresh()`, which would explain why it unstuck.

**Why a poll could fail right after 1.3:** Reset deletes the operator manifest and with it the CloudNativePG CRDs (`app/reset.sh`), and 1.3 creates them again. While an API group is being re-established, the Kubernetes API can answer with an error other than 404. `Proxy.get()` in `app/server.py` only treats 403 and 404 as "nothing to list" and raises on anything else, so `build_state()` fails and the poller marks the state `connected: false` and restarts `kubectl proxy`. A related risk in `reset.sh`: the operator delete runs as `kubectl delete -f ... --timeout=180s >/dev/null 2>&1 && ok`, so a timeout or a stuck CRD deletion is silent, and 1.3 may then apply on top of CRDs that are still terminating. Neither is proven.

**Why we cannot tell afterwards:** a failed poll leaves no trace. The poller stores the error in memory (`STATE["error"]`) and writes nothing to `state/ui.log`, which only holds the start line. The page shows the error only through the pill "kind cluster unreachable", and only while `connected` is false.

**Same family as comment 3** (Live cluster shows nothing): both are "the page stopped following the cluster". They may share a cause, but that is a guess.

**If it happens again, before re-running 1.3, capture:**

1. `curl -s -H 'Host: localhost:8090' localhost:8090/api/state | python3 -c 'import sys,json; d=json.load(sys.stdin); print(d["connected"], d.get("error"), d["ops"], d["blocked"].get("1.4"))'`
2. `KUBECONFIG=state/kubeconfig kubectl get deploy -n cnpg-system` and `kubectl get crd | grep cnpg`
3. The browser console (errors) and the pill text in the top bar.

If (1) shows `blocked` empty and the button is still grey, the page is stale (front end). If (1) shows `connected: false`, the server poll failed (server or Kubernetes).

**Fixes to consider, not made:**

- Log poll failures to `state/ui.log` with the error text (one line per change, not per poll).
- Make `Proxy.get()` retry once on 5xx before failing, and treat "group not found" (404 and 503 for a CRD group) as an empty list.
- After a step ends, have the server re-poll at once (`wake.set()` exists) and have the page gate from that fresh answer, not from the state it held before the run (`markSteps(); refresh();` in the run handler calls `markSteps()` first on the old state).
- Show a "state stale for N seconds" pill instead of silently keeping the last answer.
- Make `reset.sh` report when the operator or CRD deletion times out.

## 8. Why is the PostgreSQL version 16 and not 17 or 18? (2026-12-02)

I read "minor" as "major": the demo starts on PostgreSQL major 16.

**What the code says (verified):**

- The catalog in step 1.6 maps `16` to `16.4` and `17` to `17.5` (`app/content.py` line 228). `pg-main` and the restore clusters ask for `major: 16`.
- The Upgrades tab is the reason 16 is the start: step 6.1 moves 16.4 to 16.8 through the catalog, and step 6.2 upgrades 16 to 17 in place. The demo therefore needs a starting major below the target. 17 is also the version the Klio tab uses (`major: 17` in `app/content_more.py`), and `PG_IMAGES` in `config.env` pre-loads exactly 16.4, 16.8 and 17.5.
- Nothing in the code or README states why 16 was picked instead of an older or newer major. The README only says the original demo's 13-to-14 import path was replaced by an in-place 16-to-17 upgrade. The choice looks like "the newest pair that existed when the demo was written", not a decision, but that is my reading.

**What exists now (checked against ghcr.io, 2026-12-02):** the tags `16.13`, `17.11` and `18.4` all exist, and `18.5` and `19` do not. So 18 is available as an image and the demo's pins (16.4, 16.8, 17.5) are well behind the latest minors of their majors. I did not look for the newest minor above the ones I probed.

**Support dates (from memory of the PostgreSQL versioning policy, https://www.postgresql.org/support/versioning/, not fetched now):** each major gets about five years of support, so 16 is supported until late 2028, 17 until late 2029 and 18 until late 2030. 16 is not end of life, but it is two majors behind.

**Not verified:** whether CloudNativePG 1.30.1 supports an in-place upgrade to 18, whether Klio v0.0.20 (experimental) works with PostgreSQL 18, and whether the Barman Cloud plugin v0.15.1 does. The image existing says nothing about that.

**Options, not yet decided:**

1. **Keep 16 to 17.** Nothing to change and it is the path that has been run. Risk: a customer in 2026 asks why the demo starts on 16.
2. **Move to 17 to 18.** `pg-main` starts on 17, step 6.2 upgrades to 18, and the Klio tab moves to 18 (or stays on 17 if Klio does not support 18). It means changing the version in every place it is typed: step 1.6, step 6.1, step 6.2, the restore and Klio manifests, the intro text, README.md and `PG_IMAGES` (listed in `CLAUDE.md`, "Values `config.env` does not own"), then running the Upgrades and Klio tabs end to end.
3. **Keep the majors but bump the minors** to current ones (for example 16.13 as the "after" in 6.1). The minor-update story works with any two minors. Smallest change, and it removes the "why so old" question about the patch level.
4. **Make the versions settings in `config.env`** (`PG_FROM_MAJOR`, `PG_FROM_MINOR`, `PG_TO_MINOR`, `PG_TO_MAJOR`) so they are typed once. This removes the four-places problem for good and makes options 2 and 3 a one-line change. It is the structural fix.

**Recommendation:** option 4 first (it is rule 4 in `CLAUDE.md`), then decide between 1 and 2 after checking the three unverified points above.

## 9. After step 1.7 (ObjectStore), the object store does not show in the Platform graph (2026-12-02)

**Findings (verified in the code, not seen in a browser):**

- This is by design of the current graph, not a failed step. The Live panel draws the S3 box (cylinder labelled "S3 object store", `barman-bucket`) only inside a PostgreSQL cluster's block, and only when that cluster has a backup method: `const store = c.method !== "none" ? c.method : ...; if (store === "barman")` in `app/static/live.js` (lines 143-148). With no cluster yet, which is the case after 1.7 and until 2.1, nothing is drawn.
- The "Platform" strip at the top of the panel shows pods, not custom resources: only pods of kind `operator`, `s3` and `klio` (`live.js` line 225). After 1.7 you can see the operator, the Barman Cloud plugin and the RustFS pod there. An `ObjectStore` is a custom resource (`barmancloud.cnpg.io/v1`), not a pod, so it has no box.
- The server reads the ObjectStores (`stores_j` in `build_state()` in `app/server.py`) but exposes only their names, inside `_names`, which `public_state()` strips before sending. So the page does not know that `barman-store` exists. The step card does: its `done` (`has("stores", "barman-store")`) is evaluated on the server and turns the card to "done".
- The names `barman-bucket` and `klio-bucket` are typed into `live.js`, and the ObjectStore in step 1.7 points at `s3://barman-bucket/`. The graph is not showing what the ObjectStore says, only what it assumes.

**What you would expect:** after 1.7, the Platform strip (or the graph) shows that Barman Cloud now has a destination: the S3 service, the bucket, and the ObjectStore linked to the plugin. Today the only trace is the step turning green and the RustFS pod in the strip.

**Options, not yet decided:**

1. **Show the ObjectStore in the Platform strip.** Send a small list from the server (`stores: [{name, bucket, endpoint}]` in `/api/state`) and draw one chip per store next to the plugin pod, for example `ObjectStore barman-store · barman-bucket`. Small change, fits the existing strip.
2. **Draw the S3 box from the ObjectStore, not from a cluster.** When a store exists and no cluster uses it yet, draw the cylinder with its bucket name in a platform band, then let clusters attach arrows to it. Bigger change in `live.js`, and the one that makes the picture match the story ("define it first, then the cluster archives from its first second", the note on step 1.7).
3. **Read the bucket from the ObjectStore** (`spec.configuration.destinationPath`) instead of the hardcoded `barman-bucket`. Combine with 1 or 2. It also fixes the hardcoded name if the bucket ever changes (see `config.env`, where the bucket names are not listed at all).

**Recommendation:** options 1 and 3 together (server sends `stores` with the bucket taken from the resource, the strip shows a chip), and option 2 only if you want the S3 box visible before the first cluster. Add a `check` that every ObjectStore name `content.py` expects is exposed to the page.

**Not changed:** nothing yet.

## 10. I had to re-run 1.7 before 2.1 was activated (2026-12-02)

**This is the second time, same pattern as comment 7.** A step creates what the next step needs, it finishes successfully, the next step stays greyed out, and re-running the same step unsticks it (1.3 then 1.4, now 1.7 then 2.1). Twice in one session is a systematic cause, not bad luck, so treat 7 and 10 as one problem.

**What I checked on the server (verified):**

- The server rebuilds its snapshot every 1.5 s (nine snapshots in 12 s, gaps of 1.5 to 1.6 s), answers `/api/state` in about 2 ms, and the page polls every 1.2 s. So the server is not slow.
- With `barman-store` in place, 2.1 has no blocking reason (`ops` shows the operator and the Barman Cloud plugin installed, 1.7 is `done`). `REQS["store"]` is `has("stores", "barman-store")`, which reads the live ObjectStore list, so the rule is right.
- The wait after a step is therefore at most about 2.7 s (one server cycle plus one page cycle). You waited longer than that, so the page held an old answer.

**What I did not see:** the page itself (you stopped my browser check in comment 7), so I cannot name the cause. Verified weak spots in `app/static/app.js` that can explain a stuck grey, none shown to be the cause:

1. **Refreshes are not ordered.** The post-run `refresh()` and the 1.2 s timer can overlap, and the response that arrives last wins (`S.state = await api(...)`, no sequence number). An old snapshot can overwrite a newer one. It heals on the next poll, so alone it does not explain a long stall.
2. **A background tab is throttled by the browser.** Chrome slows timers in a tab that is not visible (to about once a second, and to about once a minute after several minutes hidden). If the demo window sat behind a terminal while step 1.7 ran, the page could hold a minute-old answer.
3. **A grey button hides the reason.** `markSteps()` keeps the last answer when a poll fails (`if (e.gate && S.state.connected)`), and a click on a blocked Run does nothing at all (`if (run.disabled || run.classList.contains("blocked")) return;`). The reasons appear only as a hover tooltip, so the user cannot tell "not ready yet" from "page is stale", and the only way out is the re-run you found.
4. **The page cannot tell its data is old.** The snapshot has a time (`t`) but the page never shows or checks it.

**Why re-running unsticks it:** the end of every run calls `markSteps(); refresh();`, which forces a fresh answer. The page does not do that by itself.

**Fixes to consider, not made:**

- Ignore out-of-order responses: number each `refresh()` and drop an answer older than the one already applied.
- After a step ends, ask for a fresh snapshot (`/api/state?fresh=1` rebuilds on the spot) and gate from that, before the next timer tick.
- Make a click on a blocked Run show the reason (toast) instead of doing nothing.
- Show a small "updated 3 s ago" marker, and turn it amber when the snapshot is older than 5 s, so staleness is visible.
- Refresh on `visibilitychange` and `focus`, so a returning tab does not wait for a throttled timer.

**To find the cause next time:** before re-running anything, in the browser console run `S.state.t`, compare it with `Date.now()/1000`, and read `S.state.blocked["2.1"]`. If the age is more than a few seconds the page is stale (points to 2 or 1); if it is fresh and `blocked` still lists a reason, the server computed it (then the `curl` check in comment 7 applies).

## 11. Keep: the simplicity of the app-writer, and the Platform items (2026-12-02)

Stephen finds the app-writer (the `app-writer` deployment that generates writes) great because it is simple, and likes the items of the Platform strip in the Live panel (operator, Barman Cloud plugin, RustFS and Klio pods as small chips). Treat both as design goals, not as things to rework:

- **app-writer:** one small Deployment, shown as one pill on the graph (`app-writer`), with an arrow that follows the host it really connects to (directly to `-rw`, or through the pooler). Changes to the writer (steps 2.5 and 2.8, `app_target()` in `app/server.py`, the pill in `app/static/live.js`) should keep it one pod, one pill, one arrow.
- **Platform strip:** one chip per platform pod, green when ready. Comment 9 (ObjectStore not shown) should be solved by adding a chip in the same style, not by a new kind of widget.

## 12. At the scale-out step (2.6) the Live diagram stays stuck on "4th node joining" although `kubectl cnpg status` says all instances are ready; running the status step unstuck it (2026-12-02)

**What you saw:** after `kubectl scale cluster pg-main --replicas=4`, the graph kept showing the fourth instance still joining. The `kubectl cnpg status` output showed it fully joined and the cluster ready and healthy. Running the status step made the diagram catch up.

**This is the fourth time the same thing happened** (comments 7, 10 and this one): the page shows an old picture, and running any step, even a read-only one, makes it current. The common factor is what a run does that the normal timer does not.

**What I checked (verified):**

- **The drawing code is not the problem.** I ran `app/static/live.js` headlessly in Node with a stubbed DOM, on your real `pg-main` state (4 instances ready) and on two synthetic states built from it: the 4th pod starting with a join job running, and the 4th pod ready with the join job succeeded. It drew the right boxes in all three, without errors: `pg-main-4` as STARTING plus a `JOB · JOIN` box, then as REPLICA plus `JOB · JOIN completed`. The stubs have no CSS, animation frames or timers, so this proves the logic, not the look.
- **Your real cluster is in the correct state now:** 4 instances, all ready, phase healthy.
- **A finished join job stays on screen for a while:** `showJob()` in `live.js` keeps a succeeded job pod drawn as a fifth box (`JOB · JOIN`, "completed") until two minutes after the pod was created. With five boxes each pod shrinks from 170 px to about 94 px wide. If the pod was created a minute earlier, the box can sit there for another minute after `cnpg status` is already green. This can read as "still joining", but it cannot explain a picture that only changes after you run a step.
- **What a run does that the timer does not:** the server wakes its poller at the start and at the end of every job (`wake.set()` in `Job.run`), and the page calls `markSteps(); refresh();` when a run ends. The server also rebuilds on its own every 1.5 s and the page polls every 1.2 s, and I measured the server doing that at the right rhythm when it is idle. So during the scale-out something delayed or dropped the normal cycle, and the extra wake-up fixed it.
- **The "alive" signal is misleading:** the dot in the Live header beats green all the time (CSS animation, `app.css` lines 240-241) and goes red only when `connected` is false. A frozen but "connected" snapshot looks alive.

**Not verified:** why the cycle stalls during a scale-out. Candidates, not tested: a slow `build_state()` while pods are being created and removed (it makes about 15 API reads and the `probe()` calls that run `kubectl exec` into the primary), a page timer or fetch that stops for a while, or the browser tab being throttled.

**To find the cause next time it freezes (before running a step):**

1. In the browser console: `fetch("/api/state").then(r => r.json()).then(d => console.log("server", d.t, "page", S.state.t, "now", Date.now() / 1000, "ready", d.clusters[0].ready))`.
2. If the page's `t` is old and the server's is fresh, the page stopped polling or applying (front end). If the server's `t` is old as well, the server's poller is stuck (server).

**Fixes to consider, not made** (they cover comments 7, 10 and 12 together):

- Make the Live header dot show data age: beat only while the snapshot is under about 3 s old, turn amber after that, with the age in a tooltip.
- Number the refresh calls and ignore answers older than one already applied.
- Add a visible "Refresh now" action on the Live header, and refresh on tab focus.
- Log the duration of each `build_state()` to `state/ui.log` when it exceeds 2 s, so slow cycles leave a trace.
- Drop a completed join job from the graph as soon as its instance is ready, instead of after two minutes.

## 13. The Live diagram is stuck and only refreshes when `kubectl cnpg status` is run (2026-12-02)

**Same bug as comments 7, 10 and 12, reported again, with one clearer detail:** the diagram does not recover by itself. It waits until a step is run (here the status step), then jumps to the current state. The diagram is not slow, it is not updating at all until a run triggers it.

**What this tells us (from the code, not from the page):**

- The server and the page both have their own timers (1.5 s and 1.2 s), and when I measured an idle server they ran on time. A run is the only thing that adds an extra refresh: the server's `wake.set()` at the start and end of a job, and the page's `markSteps(); refresh();` when the run ends (`app/static/app.js`, run handler). So the extra refresh works and the timers do not deliver, at least during these moments.
- Because even a read-only command fixes it, the data is not wrong or missing in the cluster. Only the delivery to the page is stuck.
- I could not reproduce it from the outside: the server was healthy every time I looked, and a headless render of the graph with a 4-instance state worked (comment 12).

**Priority:** this is now the most frequent problem in the demo (four reports, in Platform, in Cluster and at scale-out) and it breaks the main promise of the app: the graph shows what Kubernetes does. It is worth finding the cause before adding features.

**One check will settle it.** The next time the diagram is stuck, before running anything, paste this into the browser console (View, Developer, JavaScript Console) and send me the line it prints:

`fetch("/api/state").then(r => r.json()).then(d => console.log("server t", d.t, "page t", S.state.t, "now", Date.now() / 1000, "server ready", d.clusters[0] && d.clusters[0].ready, "page ready", S.state.clusters[0] && S.state.clusters[0].ready))`

- Server time recent, page time old: the page stopped applying updates (front end: timer, tab throttling, an exception inside `refresh()` before the graph is drawn).
- Both old: the server's poller is stuck (server: a hung call in `build_state()`, `Proxy.ensure()` waiting on `kubectl proxy`, or probes).
- Both recent but the numbers differ (`ready`): the data is fresh but the drawing is wrong (`live.js`).

**Fixes already listed in 10 and 12** (data-age dot, ordered refreshes, Refresh now, refresh on focus, slow-build logging) all stay valid. None is made yet, because I want the check above first so the fix targets the real cause.


## 14. The arrow from the app-writer does not go to the pooler until step 2.8 is run twice (2026-12-02)

**What the code does (verified):** the arrow is drawn in `app/static/live.js` (lines 113-130) from three facts: the writer pod is ready, a `Pooler` exists for the cluster, and `st.app.host` equals the pooler's name. `st.app.host` comes from `app_target()` in `app/server.py`, which reads `PGHOST` from the `app-writer` Deployment spec. The last two commands of step 2.8 (`kubectl set env deploy/app-writer PGHOST=pooler-rw`, then `rollout status`) change exactly that field, and the spec changes the moment the command is accepted. On paper the arrow is correct when the step finishes. If it is not, the page is showing an old snapshot.

**My reading:** this is the same bug as 7, 10, 12 and 13 (the page shows old state until something forces a refresh), and the second run is the forcing event. I have not proven it for this step.

**What would tell it apart:** after the first run, if the step card for 2.8 shows "done" but the arrow still goes around the pooler, the page has the new data in the card and the old one in the graph (a drawing problem). If the card is not "done" either, it is stale delivery. The check in comment 13 (server `t` against page `t`) also answers this one.

**Not verified:** whether `Pooler` pods lose or gain the label `cnpg.io/poolerName` during the rollout. If they did, the pill would show `0/2 ready` and I would expect the arrow to the services to be missing as well. Please say if you saw that.

## 15. The Prometheus pod and the metrics flow are not shown (2026-12-02)

**There is no Prometheus in this demo (verified).** Nothing in `00-provision.sh`, `manifests/` or the steps installs Prometheus, a `PodMonitor` or Grafana. The only metrics step is 2.9: it reads the exporter on port 9187 of the primary through the Kubernetes API proxy and greps a few lines. The README (line 38) says Grafana and Loki from the original demo were not rebuilt. The Klio operator is installed with `prometheus.enable=false` (step 7.1). So the graph shows no Prometheus pod because there is none, and no flow because nothing scrapes.

**The gap is real:** step 2.9 tells the story ("in production a PodMonitor feeds Prometheus") but does not show it, and the Live graph is the strongest part of the demo.

**Options:**

1. **Prometheus only, one pod, one manifest**, scraping every pod that exposes port 9187, with a `PodMonitor`-free static config. Smallest, shown in the Platform strip, with arrows from each instance in the graph. Grafana is then comment 16's decision.
2. **kube-prometheus-stack through Helm** (Prometheus, Grafana, operator, the CloudNativePG dashboard). The Helm chart is the production route and gives a `PodMonitor` that works as the docs describe. Heavier: more images to pre-load and more RAM on a laptop already running 5 kind nodes. `helm` is already a host prerequisite, so the host list does not change. A new chart is a new dependency in the sense of rule 3 of `CLAUDE.md`: it needs a written reason and your yes.
3. **Draw the arrows without Prometheus.** I advise against: the graph must not show something that is not there.

**Recommendation:** option 1 for the Cluster tab, and decide on 2 together with the Grafana link in comment 16. Image sizes and RAM for either option are not measured.

## 16. Keep: the command is visible, the documentation links, the story line and the numbering (2026-12-02)

Four things Stephen likes, recorded so nobody removes them while fixing the rest:

- **A step shows the exact command to check the result** (for example `kubectl get ...` after the apply). It teaches the commands as well as the feature. Rule: a step that changes something ends with a command that shows the change. This is also what `CLAUDE.md` says about the command in the card being exactly what runs.
- **Documentation and resource links at the bottom of each tab** (the `docs` list in `app/content.py`, rendered at the foot of the tab by `app/static/app.js`).
- **The story line and the step titles** ("Oops", "Create something worth recovering", "Metrics, out of the box").
- **The step numbers** (`2.8`, `4.5`). They are also the keys of `NEEDS`, `REQS` and `check.py`, so they stay stable ids. A renumbering recipe is in `app/CLAUDE.md`.

Note for comment 20: the title is the story line, so a second title must not replace it.

## 17. Links to the UI of the object storage and of Grafana (2026-12-02)

**RustFS (verified in the code):** `config.env` defines `RUSTFS_CONSOLE_PORT` (9001) and `app/server.py` sends it to the page as `ports.rustfs`, but I found no `port-forward`, NodePort mapping or link that uses it. `kind-config.yaml` publishes one port only (30432, PostgreSQL). So the console is probably not reachable from the laptop today. I did not test it.

**Options:**

1. **A `kubectl port-forward` started by the UI** (a "Open S3 console" button in the Platform panel that starts it and opens `http://localhost:9001`). No cluster change. The server already runs shell, but a long-lived child process needs a stop and a cleanup in `app/stop.sh`.
2. **A NodePort for the console plus one more `extraPortMappings` entry in `kind-config.yaml`.** Permanent and simple, but changing `kind-config.yaml` means recreating the cluster, so provisioning has to be re-run.
3. **A step in the Backup tab** that shows the port-forward command, in line with comment 16 (the command is the lesson). The bucket content is then visible while the backup runs.

Login for RustFS is `S3_USER` / `S3_PASSWORD` from `config.env`; showing them on the page is fine for a local demo but I would say so explicitly.

**Grafana:** same pattern, once it exists (comment 15). Links should only appear when the thing is running (`st.ops`), like the other pills.

## 18. Show the stats of the local machine and of the VM where the demo runs (2026-12-02)

**What is available without a new dependency (checked on this machine today):**

- **Docker's VM:** `docker info --format '{{.NCPU}} {{.MemTotal}}'` works and says Docker Desktop has 18 CPUs and about 16.8 GB. That is the ceiling for all five kind nodes.
- **Per node in the cluster:** `kubectl get --raw /api/v1/nodes/<node>/proxy/stats/summary` answered with CPU (nanocores) and memory (working set) for the node and for every pod. `kubectl top` does not work (no metrics-server), but this endpoint does and needs nothing installed. It goes through the same proxy the server already uses.
- **The laptop itself:** the standard library gives `os.getloadavg()` and `os.cpu_count()`; memory on macOS needs `sysctl hw.memsize` and `vm_stat` (platform-specific, not tried here).

**Proposal:** a small "Machine" strip in the Platform panel: host load, Docker VM CPUs and memory, and per node CPU and memory bars; per pod numbers could go into the pod tooltips in the Live graph. It answers "will this fit on my laptop" and shows what a failover or a major upgrade costs.

**Caution:** `build_state()` runs every 1.5 s and a slow call makes the whole UI slow (`CLAUDE.md`). `stats/summary` per node should be read by its own slower poller (every 5 s), not inside `build_state()`. I have not measured how long five calls take.

**Overlap with comment 15:** if Prometheus comes, the same numbers could come from it, but the strip does not need to wait for it.

## 19. The Live cluster graph needs `cnpg status` to update (2026-12-02)

Fifth report of the same bug (7, 10, 12, 13, and 14 for the pooler arrow). No new analysis: everything in 13 stands, including the one-line console check to run before running any step. I did not make a fix yet. The repeated reports are the reason I rank it above every feature in this list.

## 20. A step title is hard to translate into what the step does technically: add a second title (2026-12-02)

**Today a step has one `title`** (`app/content.py`, for example "Oops", "Connection pooling with PgBouncer") plus `why`. The story titles are liked (comment 16), but some say nothing technical ("Oops", "Create something worth recovering", "Metrics, out of the box").

**Proposal:** an optional second field, for example `what`, shown under the title in a smaller, monospaced or muted line. Examples (my wording, to be reviewed):

- 4.4 "Oops" with `what`: `DELETE FROM orders; pg_switch_wal()`
- 4.5 "Point-in-time recovery" with `what`: `new Cluster, bootstrap.recovery.recoveryTarget.targetTime`
- 2.6 "Scale out: add a replica" with `what`: `kubectl scale cluster --replicas=4`
- 2.9 "Metrics, out of the box" with `what`: `read the :9187 exporter through the API proxy`

**Cost:** one new key in the step dict, one line in the step card in `app/static/app.js`, a rule in `app/CLAUDE.md`, and 55 short texts to write. `check.py` can require the key later so that new steps do not skip it. I would not generate the text from the command: the point is the human summary of the technical action.

**Question for you:** should `what` be one line (the object or command touched), or a sentence? I recommend one line.

## 21. After step 4.5 nothing checks that the recovered data is the data of the chosen point in time (2026-12-02)

**What step 4.5 does (verified):** it recovers `pg-pitr` to the time stored in `pitr_mark`, then prints `select * from orders` on `pg-pitr` and a count on `pg-main`. The note says "Both orders are back, to the second". The step's `done` is only `healthy("pg-pitr")`, i.e. the cluster is ready. So the claim in the note is read by a human from a table, and neither the step nor the UI checks it. If recovery stopped too early or too late the step would still show done.

**What a check can prove:** the data had exactly two rows, `order 1` and `order 2`, and the newest `ts` is not later than the target time, and the rows deleted in 4.4 are present. For example, one query on `pg-pitr`:

`select count(*) = 2 and max(ts) <= '$TARGET' as recovered_ok from orders`

The command prints `recovered_ok | t` or `f`, so the audience sees the proof in the output. A second line can show the opposite: `select count(*) from orders` on `pg-main` is 0, so the difference between "now" and "then" is explicit.

**Making `done` real:** `done` is a function of live state, and the Live state does not hold row contents. Options: the step keeps `done = healthy("pg-pitr")` and the proof is in the output (simplest, in line with how the other steps work), or the server probes `pg-pitr` for `orders` (like `rows_at_least` does for events) and `done` also requires the row count. The second adds a probe to the poller, so I recommend the first.

**Same gap, smaller:** step 4.1 compares row counts only (the note says it expects fewer rows in the restore). The Klio tab says it closes that gap, but I have not checked whether it proves it.

## 22. Availability (tab 5): hard to see how many transactions were retried or failed (2026-12-02)

**What exists (verified):** the writer is a bash loop that runs one `psql` insert every half second and prints a line, either `N rows, written on <ip>` or `write failed: no answer in 5 s`. It has no retry: a failed attempt is simply followed by the next one. Step 5.2 greps the logs for lines without "written on" after the failover. The Live graph only shows the arrow to the current primary, no numbers.

**You mention the CloudNativePG modern demo has those counts in the graph.** I could not find that in the sibling `../cnpg` folder (a search for retry and failed found nothing), so I do not know what it counts or where it gets the numbers. Please send me the name or link; I do not want to copy a design I have not seen.

**What can be counted honestly with this writer:** successful writes, failed attempts, and the longest gap between two successes (the real outage as the application feels it). "Retried" has no meaning until the writer retries, so either drop that word or change the writer to retry a failed insert up to N times and count both.

**Options:**

1. **Counters in the writer log:** every 5 seconds the writer prints one line `ok=... failed=... max_gap=...s`. The server reads the last line of the writer's log through the same proxy (one extra small call per poll for one pod) and the graph draws two numbers next to the arrow. No new component. Counters reset when the pod restarts, which happens at 2.8, so the numbers show "since the writer started".
2. **A table the writer keeps** (`app_stats`), read by the SQL probe. During a failover the writer cannot write, so a failed count must live in the pod and be written afterwards. More moving parts than option 1.
3. **Only change step 5.2's output** to print the counts after the failover. Cheapest, but the graph still shows nothing.

**Recommendation:** option 1, and teach the audience to read the failed count and the gap during 5.2, 5.3 (switchover should show close to zero) and 5.4 (rolling restart). That contrast is the lesson of the tab. The log read every 1.2 s is a cost I have not measured.

## 23. The minor update is at Postgres 16, why not 17 (2026-12-02)

Same question as comment 8 from the other side, so only what is new. Step 6.1 moves `pg-main` from 16.4 to 16.8, and step 6.2 then upgrades 16 to 17. The minor update works with any two minors of any major, so starting on 17 does not break step 6.1.

**What is possible (tags on ghcr.io checked today):** 17.11 and 18.4 exist. The demo's pins are 16.4, 16.8 and 17.5, which are old minors of their majors.

**Option:** start `pg-main` on **17**, do the minor update 17.5 to 17.11 (or a current 17.x), and do the major upgrade 17 to 18 (comment 24). That is option 2 of comment 8, with the same list of places to change (step 1.6, 6.1, 6.2, the restore and Klio manifests, intro text, README.md, `PG_IMAGES`) and the same unverified Klio and Barman Cloud compatibility with 18. I recommend doing comment 8's option 4 (versions in `config.env`) first, so this becomes one edit.

## 24. The major upgrade could go to 18, or even 19, to start the discussion about new features (2026-12-02)

**Availability (checked today):**

- **18:** the image `ghcr.io/cloudnative-pg/postgresql:18.4` exists. The release notes at https://www.postgresql.org/docs/18/release-18.html give release date 2025-09-25.
- **19:** the page https://www.postgresql.org/docs/19/release-19.html exists and shows a release date of 2026-11-19. I read only the title and date, not the notes, and I do not know whether it is final. **The image does not exist yet under the tags I probed** (`19`, `19.0`, `19beta1`, `19beta2`, `19beta3`, `19rc1` all return 404 at `ghcr.io/cloudnative-pg/postgresql`). I did not look at other tag forms (for example with a distribution suffix) and I did not check whether CloudNativePG 1.30.1 supports 19. So 19 is not usable today, and I would not promise it in a customer demo until the image exists and the upgrade has been run.
- **18 notes (page fetched, keywords found, not read in full):** asynchronous I/O, `uuidv7()`, skip scan for B-tree indexes, virtual generated columns, OAuth authentication, and `pg_upgrade` now retains optimizer statistics. The last one is the best fit for this tab, because the in-place major upgrade is exactly `pg_upgrade`.

**How to turn it into a discussion (proposal):** after step 6.2, add a short step that proves a new feature on the upgraded cluster, for example `select uuidv7();` (fails on 17, works on 18), next to the existing check that the rows are still there. The `note` can carry two lines on what changed in 18. The same pattern works for 19 later: one new feature, one query.

**Dependencies:** this is comment 23's option (17 to 18), with the same unverified points: CloudNativePG 1.30.1 and the Barman Cloud plugin on 18, and Klio v0.0.20 (experimental) on 18. Until those are tested, I would keep Klio on its current version (17.5 in the Klio manifests) and not move it with the rest.

**Not verified:** that `uuidv7()` is in the 18 release as I read in the keyword match; I saw the word, not the sentence.


## 25. Step 6.2 (major upgrade) takes a long time and the Live graph does not update by itself (2026-12-02)

**What the step does (verified in `app/content_more.py`):** it patches `imageCatalogRef.major` to 17, sleeps 10 s, then `kubectl wait --for=condition=Ready cluster/pg-main --timeout=900s`. So it is allowed up to 15 minutes. The step itself shows that the operator takes the cluster offline, runs `pg_upgrade` in a job, then clones the replicas from the new primary one by one. The time is therefore the sum of the upgrade job and N replica clones. I have not timed it on this machine, so I cannot say how much of it is normal.

**The graph:** the same stale-page bug as 7, 10, 12, 13, 14 and 19, and this is the worst place for it because the step is long and the audience watches the graph the whole time. During the upgrade there are also two reasons for a frozen look that are not the bug:

- The primary is offline, so the Postgres probe (`kubectl exec ... psql`, every 2.5 s) fails. The server keeps an old probe for a few seconds, then drops it, so LSN and row numbers disappear (`probe()` in `app/server.py`).
- The pods change fast and in several waves (upgrade job pod, new primary, each replica clone), which is why a graph that skips a refresh is visible.

**What I could not check:** whether `build_state()` itself fails or is slow while the cluster is mid-upgrade. A failed call in the poller is not logged (comment 13). This is the best place to catch the bug live, with the console line from 13.

**Possible improvements, not made:**

1. Fix the stale delivery first (13). Nothing else helps if the page does not update.
2. Show progress on the step card while it runs: the command already waits silently, so print the phase every 10 s (`kubectl get cluster -o jsonpath='{.status.phase}'` and the job pod) in the output. The audience sees the work even when the graph is quiet.
3. Say in the `note` how long to expect (once measured).

## 26. The "done" icon is not consistent across the steps (2026-12-02)

**Cause (verified in `app/static/app.js` and `app/content*.py`):** there are two kinds of steps and they look different.

- **24 of 55 steps have a `done` function** (derived from the live cluster). Their card shows the label "to do" at the start and "done" when the cluster says so, with a grey then green dot, and the state survives a page reload.
- **The other 31 steps have no `done`** (for example 1.2, 1.4, 2.2, 2.3, 2.7, 2.9, 3.1, 3.3, 3.5, 4.2, 4.3, 4.4, 4.6, and 5.2 to 5.10 in the whole of tab 5). Their label is empty until the step is run, then it says "ran". That state exists only in the page and is lost on reload or Reset (`S.ran`).
- The tab tick (the green dot in the left menu) only counts steps with `done`, so a tab such as 5 (one step with `done`, nine without) can show complete or empty for reasons that have nothing to do with the other nine steps.

So the same green dot means "the cluster confirms it" on some cards and "you clicked Run once in this page" on others.

**Options:**

1. **One look for both:** make the two states visibly different on purpose, for example a filled green dot with "done" for derived steps and a hollow green ring with "ran" for steps that cannot be derived, with a short legend at the top of each tab. Smallest change (`app/static/app.js`, `base.css`), no content edits.
2. **Give every step a `done`.** Honest, consistent, and it survives reloads. Many steps cannot be derived from the cluster (a read-only `kubectl get`, a `SELECT`, a deliberate delete that leaves no trace such as 4.4). For those a `done` would be invented, which breaks the rule in `app/CLAUDE.md` ("do not add `done` that reads anything the cluster does not hold").
3. **Store the "ran" state on the server** (in `state/`, cleared by Reset) so that it survives a reload. `CLAUDE.md` says nothing about progress is stored on purpose; I would not change that without your yes.

**Recommendation:** option 1 now. Also decide whether read-only steps should count toward the tab tick at all.

## 27. On tab 7 (Klio) every step needs `kubectl cnpg status` to be run before the next steps become active (2026-12-02)

**Same bug as 7 and 10, again on a different tab.** The blocking of Klio steps is computed from the live state (`NEEDS` and `REQS` in `app/content.py`). For example 7.6 to 7.8 need `klio_dbs` (both `pg-klio` and `pg-barman` healthy), 7.9 and 7.10 need `klio_bkp` (both first backups completed), 7.12 needs `klio_rows` (at least 300000 rows in each cluster). The page re-evaluates these on every refresh, and running any command forces an extra refresh. That is why a status command "unblocks" the next steps, as it did in 7, 10 and 12. The data was right, the page was behind (the state I could check from the server side always was current).

**Tab 7 has two extra causes that tab 1 and 2 do not:**

- `klio_rows` reads `rows` from `pg_stat_user_tables.n_live_tup`, which is a statistic and is updated late by the stats collector and autovacuum, not an exact count. A step that waits for 300000 rows can stay blocked for a while after the load finished, even when the page is perfectly fresh. I have not measured how late.
- `klio_bkp` needs `backup_done(...)` for both clusters, and the Klio and Barman backups finish at different times, so the next step is allowed only when both are done.

**What to do:** fix 13 first, since it explains most of this. After that, if 7.12 still lags, replace `n_live_tup` with an exact `count(*)` for this one condition, or show the reason when a step is blocked (the reason is already known to the page and appears only on hover, so a user does not see why Run is grey).


## 28. The Klio server stays yellow in the Live graph (2026-12-02)

**Cause found in the code (verified, `app/static/live.js` lines 155-163):** the "KLIO SERVER" box is drawn with fill `WARM` and stroke `GOLD` as soon as the pod exists, and the colors do not look at the pod's state. Only a 10 px dot in the corner of the box turns green when the pod is ready (`kp.ready ? GREEN : GOLD`). So the box is yellow when the pod is healthy, and that is by construction, not a symptom.

**I checked the live state while writing this:** the pod `klio-dr-klio-0` (namespace `klio`) was `ready: true`, `Running`, and the server snapshot was 0.5 s old. So at that moment the box was gold and the dot green. If you see a gold dot, the pod really is not ready (or the page is stale, see comment 13). I cannot tell which from here.

**It is also a color clash:** everywhere else in the graph, solid gold with a dashed border means "pending, starting or job" (`podStyle()`, lines 49-56: dashed `GOLD` on `WARM`). A healthy Klio box in gold reads as "starting".

**Proposal:** drive the box from the pod state like the PostgreSQL pods: dashed gold and the word STARTING while not ready, and a normal solid frame (the Klio teal, which the legend already uses for "Klio stream / tier 2") when ready. Small change, in one place.

**Not checked:** the Klio pod in the Platform strip at the top uses a different code path (`updatePlatformPod`), which I did not read for this comment.

## 29. The arrow from pg-klio to the Klio server has a different color than the Barman one: why, and is it necessary? (2026-12-02)

**What it is (verified, `app/static/live.js` lines 151-153 and 168-171):** it is deliberate in the code, not an accident. Between backups, the Barman arrow is dark gold (`#b8921f`, legend: "WAL archive"), the Klio arrow is teal (legend: "Klio stream / tier 2"). During a base backup both turn coral and thicker. So the color tells the audience which mechanism is moving the WAL.

**Is it needed?** Technically both arrows say the same thing: WAL leaves the primary and lands in object storage. The difference between them is how, and that is the lesson of the Klio tab:

- Barman Cloud archives each finished WAL segment, in batches, from a sidecar straight to S3. Whatever is not archived yet is lost with the primary (the gap shown in the note of step 4.1).
- Klio streams WAL continuously to a Klio server (tier 1) which stores it on a volume, then replicates it to S3 (tier 2). That removes the gap.

A different color is a cheap way to say "different mechanism". The drawing already adds the second box (Klio server) in front of the S3 cylinder, which says it more clearly than a color.

**Options:**

1. **Keep the colors and say why** in a legend line ("gold: archived per segment; teal: streamed continuously"). Free.
2. **One color for "WAL to storage", different line style** (dashed bursts for Barman, a continuous flow for Klio). The picture then shows continuous versus per segment, not just two colors. More work in `live.js`.
3. **Same color, rely on the Klio box.** Simplest picture, loses the contrast on a quick look.

**Recommendation:** option 1 now, option 2 if you want the diagram to show the actual difference. I would not choose option 3, because the contrast is the point of tab 7.

## 30. The YAML in its own editable window, and a shell command without EOF (2026-12-02)

Extends comment 4 (which proposes splitting the heredoc out and joining it again on Run); this one adds the requirement that the shell box looks clean, with no `<<'EOF'`.

**Numbers (counted in the step data today):** 21 of 55 steps contain a heredoc: 18 with a YAML manifest (1.6, 1.7, 2.1, 2.5, 2.8, 3.2, 3.4, 4.1, 4.5, 6.1, 7.2, 7.4, 7.5, 7.8, 7.9, 7.10, 7.12, 7.14) and 3 with SQL (2.4, 4.3, 4.4).

**The catch:** the project rule is that the command shown is exactly what runs (`CLAUDE.md`). If the server silently re-inserts `<<'EOF'`, the card shows `kubectl apply -f -` while a hidden second thing feeds it. That is a small break of the rule, so the shown command has to say where the YAML comes from.

**Options:**

1. **The editor saves a file, the command applies it.** The YAML editor content is written to `state/manifests/<step id>.yaml` when you press Run, and the command reads `kubectl apply -f state/manifests/2.8-pooler.yaml`. The shell box is clean, nothing is hidden, and the file name is something the audience can copy in real life. The server only writes a file with a name derived from the step id (never from the browser), but this adds a file write to `/api/run`, so it needs `security-review`, and Reset must clear the folder.
2. **Feed it on stdin:** the command shows `kubectl apply -f - < 2.8.yaml` style text (`# YAML: see editor`) and the server pipes the editor content. Similar, with no file, but "where is the file?" is a fair question from the audience.
3. **Keep the heredoc but fold it** in the card by default (a "show YAML" toggle). Nothing changes underneath. Does not give you the separate window.

**Five steps cannot be a plain file** (4.5, 7.8, 7.9, 7.10, 7.12): their heredoc is unquoted and the shell fills in values such as `$TARGET` (the point-in-time) before `kubectl` sees the text. Options: keep the variable and write the file with `envsubst`-like substitution (a host dependency to check, `envsubst` is from gettext and I did not verify it is on the default macOS), or leave those five as heredocs and say so. I recommend leaving those five alone.

**Recommendation:** option 1 for the 13 plain YAML steps, plus the color in comment 31. Do 4 (the editor) and 30 together, since both need the card to have more than one text area.

## 31. Color on the commands, with the control commands more visible than the display ones (2026-12-02)

**Today** (`app/static/app.js` line 344): every command is one plain `<textarea class="cmd">`, one font, one color. A textarea cannot color part of its text, so any color needs an overlay (a `<pre>` with colored spans under a transparent textarea) or a read-only colored view next to the editable box. Both can be done in plain JS, in line with rule 3 (no library, no CDN).

**What is in the commands (counted):** 735 non-empty lines in 55 steps. About 78 are plumbing by shape (`echo`, `sleep`, `until`/`do`/`done`, variable assignments like `POD=$(...)`), the rest are `kubectl`, `kubectl cnpg`, `psql` and `helm` calls.

**What Stephen asked, as I read it:** three levels of attention.

1. **Control commands that act on the cluster**, strongest: `apply`, `patch`, `delete`, `scale`, `kubectl cnpg promote|restart|fencing|hibernate|backup|destroy`, `helm upgrade`. This is the line the audience should read.
2. **Commands that show the consequence**, medium: `get`, `describe`, `kubectl cnpg status`, `logs`, `wait`, `rollout status`, `psql` selects. The lesson of "how do I check it" (comment 16) lives here.
3. **Plumbing**, weakest (muted grey): `echo`, `sleep`, `until ... do ... done`, variable assignments, comments.

**Proposal:** a small hand-written classifier by the first words of each line (a few dozen lines, at the same place as the overlay), with a short legend under each card or at the top of the page: control (accent color, bold verb), check (calm blue/teal), plumbing (grey). Add syntax color for strings, flags and `$VARIABLES` in the same pass at a low contrast so it never competes with the verb.

**Risks:**

- A line like `kubectl delete pod/$PRIMARY ... --force` is a control line, but `kubectl get ... | grep` is a check, and a multi-line `kubectl apply -f - <<EOF ... EOF` needs the heredoc to be recognized as one unit. The classifier is a heuristic, not a parser, so a few lines will be classified wrong, and I would test it against all 735 lines (a small script can list every line next to its class).
- The overlay trick breaks easily with scrolling and wrapping. If that is too fragile, the alternative is a colored read-only view with an "Edit" button that switches to the textarea. It is simpler but costs the live editing feel.
- Reset must still restore the original text, and the text sent to `/api/run` must stay exactly the text in the box.

**Recommendation:** do the classifier and the legend first on a read-only colored view of one tab to see if it helps, before the overlay. It combines naturally with 30 (the YAML in its own window gets YAML colors, the shell box gets this one).

## 32. The laptop and VM resources belong in the footer of the demo window, not in the Platform frame (2026-12-03)

**Stephen:** "the laptop resource and VM resource shall be in the footer of the demo window, not in the platform frame. The link to the object store RustFS is great."

**Today:** `machineChips()` and `updateInfoChip()` in `app/static/live.js` draw `Laptop` and `Docker VM` as two chips in the Platform strip, next to the operator, plugins and stores. The data is `machine` in `/api/state` (built by `machine()` in `app/server.py`). **Keep:** the RustFS console button.

**Proposal:** a footer bar on every page showing the two chips (load, VM CPUs and memory, what the nodes use). The state does not change, only where it is drawn. The render check has a scenario for the chips and must follow.

## 33. The app-writer and the pooler as pods, like in the modern demo (2026-12-03)

**Stephen:** "make the app writer as pod as in the modern demo, do the same with pooler."

**Today:** both are `pill()` shapes (`live.js` lines 180-184): a name and a count, no state word. The instances are pod boxes with a dot, a role and numbers. The writer's state words and counters exist (idea 13 phase 1) but are written as small text next to the pill.

**Proposal:** draw writer and pooler with the same box as an instance (name, state word, dot, one line of numbers). There is no reader in this demo (verified), so "writer and/or reader" means: the reader only if a step adds one (see #38).

## 34. A vertical stack: writer and reader, pooler, services rw, ro, r (2026-12-03)

**Stephen:** "put vertically stack the app writer and/or reader, the pooler, the service rw, ro, r."

**Today:** the client side is drawn left to right (writer pill, pooler pill, then the services in front of the pods; see `live.js` around lines 174-190).

**Proposal:** one column, top to bottom: clients (writer, reader), pooler, the three services, then the pods to the right. It changes coordinates for every arrow (the writer's arrow follows the host it really connects to). Do it in one change with #33; the render check scenarios for "through the pooler" and "direct to -rw" are the test.

## 35. Show the backups in the object store, like the modern demo (2026-12-03)

**Stephen:** "display the backup in the object storage (like in modern demo)."

**Today:** the S3 cylinder shows bucket name, size and one status word; the base backups are a table under the graph (`bks`, newest ten, all clusters).

**Proposal:** list the base backups inside the object-store box (name, time, size when known), so the audience sees the archive grow where it lives. This is rank 6 of the table in idea 13 ("Object store panel"). The backup table can stay as a detail or go.

## 36. A restore should show that it reads the backups of pg-main, from the same bucket (2026-12-03)

**Stephen:** "when restoring from backup the arrow does not show it takes data from the cluster pg-main backup but from the same bucket of the restore cluster."

**Today** (`live.js` 205 and 235-241): the graph of the restore cluster draws its own S3 cylinder (`store = c.source` for a recovery cluster), labelled with the bucket and a "recover from <time>" line, and an arrow from that cylinder to the recovery pod. Nothing names the source cluster's folder, so it reads as the restore cluster's own store.

**Proposal:** name the source on the cylinder ("backups of pg-main, bucket X") and draw the arrow from the source's backup list; with #35 the base backup that is being used can be highlighted. The same applies to Klio (tier 1 and tier 2 arrows).

## 37. A small AI helper in the Bash console (2026-12-03)

**Stephen:** "have a small AI agent to answer questions about command to run to inspect the cluster and learn them. Either using an existing account that needs to be connected or embedded. Have it accessible in the bash console."

**Facts:** the console is a real PTY shell served by `/api/term/*` in `app/server.py`. `claude` (Claude Code CLI) is installed on this machine at `~/.local/bin/claude`; that is a fact about this laptop, not something README.md lists as a prerequisite.

**Decision (2026-12-03):** Stephen answered "q1. b", read as option 2 (an API key). Assumption to confirm: the question had no letters, the options in Part 4 item 11 were listed CLI, API key, leave it out.

**Options:**

1. **The local `claude` CLI**, called by the server in print mode: uses the account already connected, no key stored in the repo, no new Python dependency; works only when the CLI is installed and logged in, so it must be optional.
2. **An API key** in `config.env` and a call to the Anthropic API with `urllib` (still standard library only): works without the CLI, but stores a secret, costs money per question and needs a decision on which model.
3. **Embedded** (a local model): a large dependency and a weak answer; rejected here.

**Cautions:** rule 3 asks for a written reason and Stephen's yes for a new dependency. The server already runs shell for whoever reaches it; the helper must only suggest commands, never run them, and must not get tools. Cluster output sent to a remote service leaves the laptop: say so in the UI. The exact CLI flags must be read from the docs before the plan, not assumed.

## 38. A tab next to "Kubernetes events": the log of the app writer and reader, with KPIs (2026-12-03)

**Stephen:** "create a tab next to Kubernetes events to have the log of the events from the app writer and reader with KPIs retry transaction count, fail transaction count from the last event logged. Keep at the top of the list the total count of retrial, failed and time of disconnection."

**Today:** the Kubernetes events card sits under the graph (`drawEvents` in `live.js`). The writer prints a counters line `HH:MM:SS <result> ok=N failed=N down=S gap=S max=S` that `app/writer.py` parses; the server keeps only the last sample (`WRITER`), not a history. The writer has no retry (a failed write is counted, not repeated) and there is no reader (verified).

**Proposal:** two tabs on that card: "Kubernetes events" and "Workload". The Workload tab keeps a short history of samples (a bounded list in the server), shows at the top the totals (failed, retried, time disconnected) and below one row per logged event with the counters at that time. "Retries" and the reader need new steps; without them the tab shows failed and down time only. Related: idea 8 (built) and #22.

## 39. Show the namespaces: the main cluster's always, the others as small boxes that open on click (2026-12-03)

**Stephen:** "in the diagram the pods should be displayed in their namespace. Have the namespace with the main postgres cluster always displayed. But the other namespaces in the platform box as small boxes as up now. By clicking on the label it gets displayed on the diagram with the pods in it. Have an icon to minimize in the platform frame or hide from the main diagram."

**Facts (read in `app/server.py` and `app/static/live.js`):**

- The demo uses `demo` (the PostgreSQL clusters, `app-writer`, the pooler), `klio` (the Klio server, on the reserved node), `default` (RustFS), plus the operator's namespace and cert-manager (`config.env` `NS_DEMO`, `NS_KLIO`, `NS_INFRA`).
- Every pod in the state carries `ns` (`pods.append({"ns": ns, ...})`), so the data is there. The graph draws pods by cluster, never by namespace; the Platform strip shows the operator, S3 and Klio pods as chips with no namespace label.
- `server.py` reads only `demo` and `klio` for events, secrets, services and the writer log, and filters pods by kind. A namespace such as `cert-manager` or `cnpg-system` would need new reads.

**Proposal:** a frame labelled `demo` around the main cluster's pods, always drawn. Every other namespace is a small chip in the Platform frame carrying its label (`klio`, `default`, ...). A click on the label opens it as a frame on the diagram with its pods; each opened frame has a minimize icon (back to a chip) and a hide icon (gone from the diagram, chip stays). The open and closed state belongs to the page session, not to the server.

## 40. Expanding the Live diagram should give it space, not just zoom it (2026-12-03)

**Stephen:** "when the live diagram expands it just zooms the diagram. The nodes should stay the same size but the diagram should gain more space to display more nodes and rearrange to be more readable. The expanded diagram could open on a separate window."

**Facts (read in `app/static/live.js` and `app/static/app.css`):**

- The Expand button (`toggleFull`, `live.js` line 57) only adds the class `full` to the panel: `.live.full` is a fixed overlay (`inset: 4vh 3vw`) and `.live.full svg.graph` allows 1100 px instead of the panel's width.
- The drawing itself does not change: the SVG has a fixed width `W = 760` (`live.js` line 6) and one cluster band is `BAND = 372` units high. The browser scales the same drawing up, which is the "zoom" Stephen sees.
- The pods of a cluster share one row of `cw = 540` units, each at most 170 wide (`pw = Math.min(170, ...)`, line 150), so more instances make each pod narrower instead of adding room. Only the `.nodes` strip gets a 4-column grid when expanded.

**Proposal:** the graph is drawn for the width it is given: `W` comes from the container (the expanded panel or the window), pod boxes keep their size, a row wraps to a second line when the pods no longer fit, and the services, Platform chips and the object store move to use the free space. Optionally a "pop out" button opens the same graph in a separate browser window (a second page of the same app that shows only the Live panel and polls `/api/state` by itself), for a second monitor.

## 41. A drop-down on Reset the demo to reset several tabs (2026-12-03)

**Stephen:** "for the reset demo give a drop down menu to allow reset multi page 01-platform, 02-cluster, ...". (Written as "et demo"; read as "reset demo".)

**Facts (read in `app/reset.sh`, `app/server.py`, `app/static/app.js`):**

- The tabs are 01 Platform, 02 Cluster, 03 Backup, 04 Recovery, 05 Availability, 06 Upgrades, 07 Klio.
- `/api/reset` takes no input and always runs `bash app/reset.sh` (`server.py` line 819). The script removes everything in one pass: workloads, clusters, backups, poolers, the Klio servers and volumes, the operators and plugins, the image catalog, and the S3 buckets; it keeps kind, images, cert-manager, RustFS, the Age key and the UI.
- Tabs depend on each other (`NEEDS`, `REQS`): the operator from 01 must exist for any cluster, and the cluster from 02 for 03 and 04. Removing the operator with a cluster still there would leave a cluster nobody manages.
- Tabs 05 and 06 do not create objects, they change the running cluster (pods killed, the image moved to a new major). **Not verified:** the full list of objects each tab creates; the plan needs that table, built from the steps' commands.

**Proposal:** a small arrow on the Reset button that opens a list "Back to the start of: 01 Platform ... 07 Klio" (plus the current "everything"). Choosing a tab removes what that tab and the tabs after it created, so the page is where it was before the tab was run. A tab that changed things in place (05, 06) cannot be undone by deletion: its entry resets back to the start of 02, or is not offered.
