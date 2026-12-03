# Experiment summary and conclusion

Branch `stephen_get_lucky`, run of 2026-12-02, summary of 2026-12-03. The long version, with every table and the evidence, is `Experiment report.md`.

## The question

If Claude is given a list of improvement ideas and left to run without asking anything, which ideas does it pick, how much does it improve the demo, and how refined is the result?

## What was run

| | |
| :-- | :-- |
| Project | CloudNativePG Studio: a GUI-driven CloudNativePG demo on a local kind cluster |
| Input | 31 comments written by Stephen after using the demo, turned into 13 ideas with a build order |
| Instruction | The saved prompt `/get-lucky`: never ask questions, log each assumption with a confidence, budget 150 USD, Sonnet at most, one commit per idea, a refactor commit, a final report |
| Model | `claude-sonnet-5-5` on all 194 API calls (no Opus, no Haiku) |
| Time | About 40 minutes (22:45 to 23:24 local) |
| Cost | About 23 USD, estimated from the session logs with assumed prices; the run's own estimate (85 USD) was wrong by about 3.5 times |

## What happened

- **9 of 13 ideas implemented**: page follows the cluster, setup fails loudly, proof in steps, versions in one place, quick graph fixes, availability counts, Reset in the top bar, minimizable consoles, the docs fix.
- **3 in part**: the step card (second title and colored commands, not the editor), graph additions (ObjectStore chip, machine chips, RustFS console button; not Prometheus or Grafana), the modern-demo graph ideas (writer states, disk badge, CPU, events; not the Metrics tab).
- **1 deferred**: PostgreSQL 17 to 18, because compatibility with the operator, the Barman plugin and Klio was untested.
- **Size**: about +1,160 lines in 17 files. Checks went from none to a 138-line consistency check and 20 render-check scenarios (both green on 2026-12-03). All 55 steps got a one-line description.

## What the evidence supports

- **The ideas came from Stephen, not from Claude.** The experiment tested prioritization and execution, not invention.
- **Claude was conservative.** It built what a check could prove, wrote tests for it (about 27 percent of the new lines), and parked everything that needed a human decision, a security review, a new component or a test it could not run.
- **The demo teaches and shows more**: step descriptions, colored commands, arrow legend, progress in the long step, a verdict on recovered data, status words, CPU, disk fill, events, writer counters, machine chips.
- **Setup and Reset are safer** and **the repo is easier to change** (one place for versions, checks that fail when a version is typed elsewhere, state logic in small testable modules).

## What it does not show

- **Whether the main complaint is fixed.** The page that shows old state was mitigated, not diagnosed. Its cause was never seen.
- **Whether it is better to present.** One person looked at screenshots of one tab. The Reset dialog, console Minimize, click-to-edit, tab 7 and steps 5.4 and 6.4 were never exercised in a browser.
- **Whether the self-reported numbers can be trusted.** The cost estimate was off by 3.5 times and the "confidence" labels are opinions. The git history and session logs were the reliable source.

## After the run

Stephen added 10 comments (31 to 41) and 9 ideas (13 to 22), none built yet. Five of the comments react to what is now on screen (placement of the machine chips, writer and pooler as pods, backups in the object store, the restore arrow), one placement was wrong (machine chips belong in a footer), and the RustFS link was called great. None of the ten reports a broken step. The focus moved from correctness and setup to layout and readability of the Live graph.

## Conclusion

1. **Free running works for well-bounded work.** With a ranked list, rules in the repo and a check suite, 12 of 13 ideas were built (9 fully) in 40 minutes for about a sixth of the budget, and the checks were green at the end.
2. **It cannot replace looking.** The parts that needed a person are exactly the unproven ones, and the experiment left them unproven.
3. **The result is a better base, not a finished product.** The feedback after the run refines it (layout, placement, labels) and does not reject it. That is the outcome a good first pass should have.
4. **Trust the logs, not the self-report.** Cost, confidence and "verified" claims must come from the git history, the session logs and the checks.
5. **Next time**: count cost from the logs during the run, require an independent review for every idea that touches `/api/run` or the consoles, and say what to do when another run is editing the same files.
