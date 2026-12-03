# Implementation plan (index)

The order in which the ideas of `Branch ideas.md` are built, and what is shared between them. **This file holds no plan of its own:** each idea's plan (objective, decisions, line items, verification, what is still open) is in `plans/<Idea_name>/README.md`, the single source for that idea. The earlier version of this file carried a second copy of every plan; it is in git history (`git log -- "Implementation plan.md"`) if you need the original wording.

**Merging.** Ideas whose implementation touches the same code are one work package (WP), so each file is opened once and each change is reviewed once.

| WP | Ideas merged | Why one package | Plan | State |
| :-- | :-- | :-- | :-- | :-- |
| **WP0** Test harness | (from the modern demo, idea 13 part D) | Every later package needs a render check | below | Built (`app/tests/render_check.js`) |
| **WP1** The page follows the cluster | 1, and the cadence item of 13 | One bug, one set of files (`app.js`, `live.js`, `server.py` poller) | [Page_follows_cluster](plans/Page_follows_cluster/README.md) | Built |
| **WP2** Scripts and docs that fail loudly | 3, 12 | Shell scripts and docs, no UI | [Setup_fails_loudly](plans/Setup_fails_loudly/README.md) | Built |
| **WP3** Platform strip and status words | 2 (Klio box, arrow legend), 7 (ObjectStore chip), 13 phase 1 | All are `live.js` chips and boxes, plus one `stores` field | [Live_graph_states](plans/Live_graph_states/README.md) | Built |
| **WP4** Measurements on the graph | 7 (machine stats), 13 phase 2 | One sampler and one probe feed every number | [Instance_measurements](plans/Instance_measurements/README.md) | Built; the numbers were later removed on `main` (`42bbcb1`) |
| **WP5** Writer states and counts | 8, 13 phase 3 | The same feature | [Availability_counts](plans/Availability_counts/README.md) | Built |
| **WP6** The events card | 13 phase 4 | Own card, own server read, own security review | [Events_card](plans/Events_card/README.md) | Built |
| **WP7** Top bar: Reset and consoles | 9, 10 | Both change the top bar and `openModal` in `app.js` | [Top_bar_reset_and_consoles](plans/Top_bar_reset_and_consoles/README.md) | Built |
| **WP8** Proof in the steps | 2 (progress in 6.2), 4 | Content edits in `app/content*.py` plus the done mark | [Proof_in_steps](plans/Proof_in_steps/README.md) | Built |
| **WP9** The step card | 6, 15 | One card in `app.js`, in three gated stages | [Step_card](plans/Step_card/README.md) | Stages 1 and 2 built, stage 3 (editor) open |
| **WP10** Links to the UIs and Prometheus | 7 (Prometheus, links) | New components, needs the developer's yes (rule 3) | [UI_links_and_Prometheus](plans/UI_links_and_Prometheus/README.md) | RustFS link built, Prometheus open |
| **WP11** Versions | 5, 11 | 11 is a small change after 5 | [Versions_in_one_place](plans/Versions_in_one_place/README.md) | Part 1 built, part 2 open |

Idea 13 is spread over WP1, WP3, WP4, WP5, WP6 and WP10 because its five phases land in different code. Ideas 14 to 24 have no work package yet: a package is added here when a plan folder exists for them and they share code with another idea.

---

## Common context (every package assumes this)

- **Repo rules:** `CLAUDE.md` and `app/CLAUDE.md`; read both first. The six rules (one provision script, one deprovision script, minimal dependencies, easy-to-change code, checks pass, docs follow) stay true after every package.
- **Commits:** one commit per line item; the message says what changed and why, plus what was run and what was not (for example "step 5.3 not run against a live cluster"). No push, no pull request, no merge to `main` unless the developer asks. Do not write "tests pass" for a change that only ran `check.py`.
- **Checks that exist:** the commands in `CLAUDE.md` ("Commands"), including `node app/tests/render_check.js`.
- **Live cluster:** exists only when `kind get clusters` lists `cnpg-demo`; provision with `./00-provision.sh`. Use `export KUBECONFIG="$PWD/state/kubeconfig"` in a terminal. Never read `state/kubeconfig` or `keys/`.
- **Restart rules:** `app/static/` changes need a browser reload; `app/server.py` and `app/content*.py` need `app/start.sh`.
- **Out of scope for the whole plan:** loosening `_ok_host`, the `X-Demo` header or the 127.0.0.1 bind; storing step progress on the server; a framework, bundler or CDN script on the page; the modern demo's workload frame, pause and settings pop-ups, disk guard, held start, remote-cluster layout.
- **Delegation:** the orchestrator directive asks for the `task-delegate` subagent, which is not available in every session. If it is missing, the main session does the work and says so in the commit message.
- **Decisions:** each plan folder records its decisions with a date. Open decisions are the editor (`Step_card`), Prometheus (`UI_links_and_Prometheus`) and PostgreSQL 17 to 18 (`Versions_in_one_place`).

## WP0. Test harness

`node app/tests/render_check.js` draws the Live graph from built and recorded states with a stubbed DOM, with no browser (Node is already assumed for `node --check`). It turns the stale-page report into a test (a snapshot 10 s old shows the amber dot). A scenario is added with the feature that needs it; the plan folder of that feature says which.

## Build order used by the `/get-lucky` run (2026-12-02)

WP0 (before the run took over), WP1, WP2 (and the docs fix of idea 12), WP3, WP8, WP11 part 1, WP7, WP5, WP4, WP6, WP9 (stages 1 and 2), WP10 (the console link only). Not built: WP9 stage 3, WP10 Prometheus, WP11 part 2. The order differs from the suggested one below only where a package had no dependency: WP7 went before WP4 because it is a visible fix that needs no new data. Status of each idea and its commit: `Branch ideas.md`.

## Order and dependencies

```
WP0 ─┬─ WP1 ─┬─ WP3 ─┬─ WP4 ─┬─ WP5
     │       │       │       └─ WP6
     ├─ WP2  │       └─ WP10 (needs yes)
     │       ├─ WP7
     │       ├─ WP8 ── WP9 (gated review)
     └───────┴─ WP11 (11.1 any time after WP0; 11.2 last)
```

Suggested order: **WP0, WP1, WP2, WP3, WP8, WP11 (part 1), WP4, WP5, WP6, WP7, WP9, WP10, WP11 (part 2)**. WP1 first because every later UI check is unreliable while the page can show old state. WP2, WP8 and WP11 part 1 are independent of the UI and can run in parallel with WP1. WP9 is last among the UI work because it rebuilds the step card the others only read.

Effort (an estimate made before the run, not measured): WP0 S, WP1 M, WP2 S, WP3 M, WP4 M to L, WP5 M, WP6 M, WP7 M, WP8 S to M, WP9 L, WP10 M to L, WP11 M then L.

## Overall success of the plan

1. Every package's own checks pass, and each commit says what was run and what was not.
2. The six rules of `CLAUDE.md` are true: provisioning still ends with the UI on :8090 and is re-runnable, deprovisioning leaves `state/` empty, the server is stdlib only, the page has no framework or CDN, `check.py`, the syntax checks and the render check are green, and README and the CLAUDE.md files state what is now true.
3. The stale-page scenarios of WP1 pass without running a status step.
4. A built idea leaves the files as `docs/workflow.md` ("When an idea is built") says, and its row here shows the new state.
5. Nothing is pushed or merged to `main` unless the developer asked.

## Risks and open points

- **WP1 may not fix the cause.** The root cause was never observed. If a scenario still sticks, stop and read the log and the console check before building more UI on top.
- **Band width.** The Live band is 760 px wide and an instance box already has four lines; check at 4 instances.
- **Rule 3.** WP10 is the only package that adds a component; WP9's editor uses no library.
- **Not verified:** the cost of reading events and the writer log per poll; how the kubelet summary behaves across pod restarts in kind; compatibility of the operator, the Barman plugin and Klio with PostgreSQL 18.
