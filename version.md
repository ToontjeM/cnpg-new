# Version history

What changed in the demo, in plain words, newest first. The first entry is the branch in progress; the rules for keeping it are in `CLAUDE.md` ("version.md").

## In progress: `stephen_get_lucky` (an experiment: Claude over a list of ideas)

**Goal.** Find out how much effort it takes to iterate from one improvement idea to the next without spending much time: the demo's ideas, written from a first full run, were given to Claude to implement without asking questions, and the result was measured (`Experiment summary.md`, `Experiment report.md`).

**Impact on the demo.** Someone running the demo sees more of what is going on and gets fewer silent failures:

- The page says how old its data is and no longer shows a stale picture after a step, as far as could be tested (idea 1; the cause of the earlier "stuck page" reports was never seen, only mitigated).
- Each step has a one-line statement of what it does, and commands are colored by role: what acts on the cluster, what checks it, what is plumbing (idea 6, stages 1 and 2).
- The Live graph shows status words on boxes, an events card with time since the start, the app-writer's counters (writes, failed attempts, time without writes) and an ObjectStore chip with a link to the RustFS console (ideas 2, 7, 8 and 13).
- The Reset button sits in the top bar, is off when there is nothing to reset and asks for a real confirmation; the consoles can be minimized (ideas 9 and 10).
- Step 4.5 prints whether the recovered data is the data of the chosen point in time, and step 6.2 prints progress (idea 4).
- Setup is safer: `age` is optional, the demo never inherits another project's `KUBECONFIG`, and Reset reports a timeout instead of hiding it (idea 3).
- PostgreSQL versions live in one place (`config.env`), and a check fails when one is typed elsewhere (idea 5).

**Big changes behind it.** A check that the step wiring is consistent (`app/check.py`) and a render check of the Live graph (20 scenarios), both new; two small tested modules for the state logic (`app/kube_stats.py`, `app/writer.py`).

**Working rules written down.** `CLAUDE.md` (kept short) holds one objective per branch, squash merge and this file; `docs/workflow.md` holds the idea, plan and maturity process. They change how work is done, not the demo; a merged branch is deleted, and an experiment branch is tagged first. An idea's plan now lives only in its `plans/<Idea_name>/` folder; `Implementation plan.md` shrank from 388 to 73 lines and is an index (the old copy of each plan is in git history, the parts still open moved into the plan folders of the editor, Prometheus and PostgreSQL 18).

**Not done or not verified.** Not built: PostgreSQL 17 to 18 (compatibility untested), the YAML and SQL editor, Prometheus and Grafana. Never exercised in a browser: the Reset dialog, console minimize, click-to-edit, tab 7, steps 5.4 and 6.4. On `main`, a later commit by another developer removed the CPU, backends, machine chips and disk badge and replaced the step 6.2 progress with a fix of the cause of the wait.

**Ideas.** 1 to 13 (more than one, on purpose: this branch is the experiment).

## v5, 2026-12-03

Stephen's improvements merged: floating consoles, known logins, a fix of step 6.2 (tag message; detail in the commit `42bbcb1` on `main`).

## Earlier versions (from the tags)

- **v4:** a Backups table, Klio graph fixes, a clean-up step 7.11.
- **v3:** an interactive Bash console in the top bar.
- **v2:** step gating, repeatable backups, primary fencing, switchover restarts.
- **v1:** the interactive CloudNativePG demo on kind.
