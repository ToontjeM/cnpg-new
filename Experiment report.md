# Experiment report: what happens when Claude is given a list of ideas and runs freely

Branch `stephen_get_lucky`, run of 2026-12-02 (about 40 minutes), report written 2026-12-03.

## 1. The experiment and its three questions

**Origin and end goal.** The repo started as a vibe-coding experiment by Ton. Stephen took it, ran through the demo, and dumped comments and ideas about what works, what does not and what could be improved from their own experience. Claude's way of implementing ideas was changed (rules in `CLAUDE.md`: an ideas file, one plan per idea, a maturity level, questions answered before building below High maturity), and then Claude was left to run freely over the whole list. The end goal is to learn how much effort it takes to iterate from one idea to the next without spending much time, both for the person (putting an idea in, checking the result) and for Claude (building it). Section 9 answers that.

**Setup.** CloudNativePG Studio is a GUI-driven CloudNativePG demo on a local kind cluster (Python standard library server, plain JavaScript page). Stephen used it, wrote 31 comments, and Claude turned them (plus a study of a sibling demo) into 13 ideas with a build order. Then the saved prompt `/get-lucky` (`.claude/commands/get-lucky.md`) let Claude work alone: never ask questions, log every assumption with a confidence, a budget of 150 USD, Sonnet at most, one commit per idea, a separate refactor commit, and a final report.

**Questions Stephen asked.**

1. Given a list of ideas and freedom, what does Claude do with it?
2. How much improvement is there between the first version and this one?
3. How much more refined are the demo and the repo?

**What the evidence is.** Git history (`bede330` is the first version on `main`; `7ba1a07` is the end of the run), the checks in the repo, the session logs (time and tokens), and the notes in each plan folder. Where a claim rests on a guess, the text says so.

## 2. Answer to question 1: what Claude did with the freedom

**The ideas were not invented by Claude.** The list came from Stephen's own comments after real use. The experiment therefore tested prioritization and execution, not invention. To my knowledge nothing outside the list was started.

**What Claude chose, and the pattern in the choices.**

| Choice | What happened |
| :-- | :-- |
| Order | Started with the main complaint (the page shows old state, 8 reports), then setup failures, then the cheap fixes, then the features that share files. |
| Cheap to prove first | Built what a check can prove (step wiring, versions, parsers) before what needs a look in a browser. |
| Deferred, never forced | Idea 11 (PostgreSQL 17 to 18: operator, Barman plugin and Klio never tested on 18), the editor stage of idea 6 (adds a file write to `/api/run`, needs a security review), Prometheus and Grafana (a new component needs Stephen's yes), and the Metrics tab. Every deferred item was one that needed a human decision or a test that could not be run. |
| Modified, not just built | Idea 8 (availability counts) was changed after a three-agent review; the arrow colors of idea 2 were left alone and a legend added; idea 6 was built in two of three stages. |
| Added tests unprompted | About 27 percent of the new lines are checks (see section 3). |

**In short:** left alone, Claude behaved conservatively. It did the verifiable work, wrote checks for it, and parked anything risky, new, or needing a decision. It did not take initiative outside the list.

## 3. Answer to question 2: how much was done

Measured from `bede330` (first version, `main`) to `7ba1a07` (end of the run).

| Measure | First version | End of the run |
| :-- | :-- | :-- |
| Lines in the app, scripts, config and README (17 files changed) | baseline | +1,163 / -170 |
| Consistency checks (`app/check.py`) | none | 138 lines: step wiring, no version typed outside `config.env`, a one-line `what` on every step, parsers for the new state |
| Render check of the Live graph (`app/tests/render_check.js`) | none | 20 scenarios, all pass (re-run on 2026-12-03) |
| Steps with a plain-language second line (`what`) | 0 | 55 of 55 |
| Python modules with pure, testable logic | none | `app/kube_stats.py`, `app/writer.py` |
| PostgreSQL versions | typed in several places | one place, `config.env`, filled into step text by tokens |
| Plans, one folder per idea | none | 11 folders with decisions, confidence and what was not run |
| Commits in the run | | 16 on top of the planning commits |

**The ideas, one by one** (decision, commit; confidence is Claude's own):

| Idea | Decision | Commit | Confidence |
| :-- | :-- | :-- | :-- |
| 1 Page follows the cluster | Implemented | `1862a60` | High for the mechanics, low that it fixes the root cause |
| 2 Graph quick fixes | Implemented | `9723244`, `ec11bdb` | High |
| 3 Setup fails loudly | Implemented | `5ce5064` | High |
| 4 Proof in steps (PITR verdict) | Implemented | `ec11bdb` | High |
| 5 Versions in one place | Implemented | `07f65aa` | High |
| 6 Step card | Stages 1 and 2 | `0a72d54` | Medium |
| 7 Graph additions | In part (ObjectStore chip, machine chips, RustFS console button) | `9723244`, `5a87b2b`, `3a316f6` | Medium |
| 8 Availability counts | Implemented, modified | `92cb1cb` | High server side, medium on the display |
| 9 and 10 Reset in the top bar, minimizable consoles | Implemented | `e37701a` | Medium |
| 11 PostgreSQL 17 to 18 | Deferred | none | Compatibility untested |
| 12 Dangling `../cnpg` docs | Implemented | `92b41f2` | Medium |
| 13 Modern-demo graph ideas | Phases 1 to 4 | `9723244`, `5a87b2b`, `92cb1cb`, `cc46955` | Medium |

Of 13 ideas: 9 implemented (1, 2, 3, 4, 5, 8, 9, 10, 12), 3 implemented in part (6, 7, 13), 1 deferred (11; its first part, versions in one place, was delivered as idea 5).

## 4. Answer to question 3: how much more refined

**What is better and was shown to be better.**

- **The demo teaches more.** Every step has a one-line statement of what it does, commands are colored by role, a legend explains the arrows, step 6.2 prints progress, and step 4.5 prints a verdict on the recovered data instead of leaving the reader to judge.
- **The Live graph says more.** Status words on boxes, CPU, backends, disk fill, an events card with time since the start, the writer's counters (ok, failed, time without writes), laptop and Docker VM chips, an ObjectStore chip and a link to the RustFS console.
- **Setup and Reset are safer.** `age` is optional, the demo never inherits another project's `KUBECONFIG`, and Reset reports a timeout instead of hiding it.
- **The repo is easier to change.** Versions live in one place and a check fails if one is typed elsewhere; the state logic that can be tested without a cluster moved into two small modules; a Sonnet review of the whole run found real edge-case bugs (an older snapshot overwriting a newer one, one bad node stopping the CPU sampler, a stuck Reset button), fixed in a separate refactor commit.

**What was verified how.**

| Evidence level | Items |
| :-- | :-- |
| Run against a live cluster | The new state fields, steps 1.x, 2.1, 2.4, 2.5, 3.2, 4.3 to 4.5, 5.2, 5.3, 6.1, 6.2, the RustFS port-forward |
| Seen only in a headless Chrome screenshot | The Cluster tab: Reset button, chips, disk badge, CPU, writer text, events, colored commands, legends (this caught one overlap, fixed) |
| Not exercised in a browser | The Reset dialog, console Minimize, click-to-edit, the console button click, the amber and red data-age dot in real time, steps 5.4 and 6.4, tab 7 |
| Not known | Whether the stale-page bug (the main complaint) is fixed: its root cause was never observed, only mitigated |

**The honest limit.** "More refined" is supported by checks and by one person looking at screenshots. No second person used it, and there was no before and after test with a presenter. What can be said is: more is verifiable than before (0 render checks to 20; no consistency check to a 138-line one) and the visible features Stephen asked for exist. Whether the demo is better to present is not measured.

**A finding the run produced.** On this laptop a switchover left the writer without writes for 10.0 seconds (13 failed attempts) and a failover for 6.9 seconds, one run each, cause not investigated. This contradicts what the ideas file expected, and it came only because idea 8 made the number visible.

## 5. Cost, time and where the run left its own rules

| | |
| :-- | :-- |
| Wall-clock time | About 40 minutes (22:45 to 23:24 local, 2026-12-02), with a short pause for a collision (below) |
| API calls and tokens | 194 calls, 215 thousand output tokens (this session 131, review agents 20, an earlier terminal run 43) |
| Cost | About 23 USD, estimated at 3 USD per million input and 15 per million output tokens with cache pricing; the Sonnet 5.5 prices are unknown to me, so this is approximate. The budget was 150 USD. |
| The run's own estimate | About 85 USD. It was wrong by a factor of about 3.5: the estimate was made from memory, not from the logs. |

**Where the run departed from the prompt.**

- The three-agent review ran for one idea (8), not for every non-trivial idea. The others got an inline assessment, stated in each plan.
- Self-grilling was done inline, not as separate rounds with sources for each question.
- Ideas were grouped into fewer commits (for example 2, 7 and 13 phase 1 together; 9 and 10 together), and there was one refactor pass at the end instead of one per idea.
- A second `claude -p /get-lucky` run was already editing the same files in a terminal. The run stopped, reported it, and continued only after Stephen chose to take over. Its first commit (`92b41f2`) and some uncommitted edits were reviewed and kept.
- The `/get-lucky` rule of "one commit per idea, pushed immediately" was not checked commit by commit; the whole branch was pushed by the end.

## 6. What to take from it

1. **Free running worked for well-bounded work.** With a ranked list, rules in the repo (`CLAUDE.md`) and a check suite, 9 of 13 ideas landed fully (3 more in part) in 40 minutes for about a sixth of the budget, and the checks were green at the end of the run (re-run on 2026-12-03).
2. **It does not replace looking.** The parts that needed a person (the page in a real browser, whether the stale-page bug is gone, whether the drop-down feels right) are exactly the parts that are unproven.
3. **Its self-reported numbers need checking.** The cost estimate was off by 3.5 times, and "confidence" labels are opinions. The logs and the git history were the reliable source.
4. **The prompt could be tighter.** Counting cost from the session log, requiring one agent review for every idea that touches `/api/run` or the consoles, and stating a rule for a run that collides with another one would have removed the three main deviations.
5. **The backlog kept growing.** After the run Stephen added ideas 14 to 22 (Intro picture label, YAML editor merged into 6, graph layout round 2, backups in the object store, an AI helper, a Workload tab, namespaces, a space-giving Expand, reset in parts). They are written down and not built; that is the next experiment.

## 7. Where to look

- The ideas and their status: `Ideas for improvement.md` (section "Status after the /get-lucky run")
- One plan per built idea: `plans/<Idea_name>/README.md`
- The build order that was used: `Implementation plan.md`
- Stephen's comments and the findings: `COMMENTS.md`
- The prompt: `.claude/commands/get-lucky.md`
- The checks: `python3 app/check.py` and `node app/tests/render_check.js`

## 8. Status after the run: what Stephen added afterwards (2026-12-03)

| | At the start of `/get-lucky` | Now | Change |
| :-- | :-- | :-- | :-- |
| Comments (`COMMENTS.md`) | 31 (#1 to #31) | 41 (#1 to #41) | +10 |
| Ideas (`Ideas for improvement.md`) | 13 | 22 | +9 (one, idea 15, is merged into idea 6, so 8 separate new pieces of work) |
| Model used by the run | | `claude-sonnet-5-5` on every one of the 194 API calls (main session, review agents, the earlier terminal run); no Opus, no Haiku | |
| Time of the run | | About 40 minutes | |
| Cost of the run | | About 23 USD (approximate, see section 5) of the 150 USD budget | |

**Outcome of the 13 starting ideas:** 9 implemented, 3 implemented in part (6, 7, 13), 1 deferred (11). None is built from the 9 new ideas.

**The nine new ideas.** Ideas 14 and 15 have no comment number; ideas 16 to 22 come from comments #32 to #41.

| Idea | Summary | Comment | Size | Related to the run's work |
| :-- | :-- | :-- | :-- | :-- |
| 14 Intro picture is an animation | Label the architecture picture on tab 00 as an illustration, and point to the Live panel as the real, live version | none | S | Not related |
| 15 YAML file and an editor under the command box | The `apply` command calls a YAML file; an editor right under the command box shows and edits it. Merged into idea 6, stage 3 | none | merged | The stage the run deferred |
| 16 Graph layout, round 2 | Laptop and VM chips in a page footer, app-writer and pooler drawn as pods, one vertical stack (writer or reader, pooler, services rw, ro, r) | #32 #33 #34 | M | Reacts to the machine chips and the writer pill built in the run |
| 17 Backups in the object store | The S3 box lists the base backups; a restore shows that it reads `pg-main`'s backups from the same bucket | #35 #36 | M | Reacts to the backup table and the restore arrow |
| 18 AI helper in the console | Suggests commands to inspect the cluster; options: local `claude` CLI, API key or none (not decided; a key must stay out of the tracked `config.env`) | #37 | L | New |
| 19 Workload tab | A tab next to Kubernetes events with the writer and reader log and totals of retries, failures and time disconnected | #38 | M | Builds on idea 8's counters |
| 20 Namespaces in the graph | The main cluster's namespace always framed; the others as small chips in the Platform frame that open on click, with minimize and hide icons | #39 | M to L | New |
| 21 Expand gives space, not a zoom | Nodes keep their size when expanded, the layout rearranges for the width, optional pop-out window | #40 | M to L | Reacts to the Expand button |
| 22 Reset in parts | A drop-down on Reset to go back to the start of a chosen tab | #41 | M | Extends idea 9, built in the run |

**What the new comments say about the final product.**

- **They refine, they do not reject.** Five of the ten new comments (#32 to #36) react to what is on the screen after the run: the machine chips, the writer and pooler pills, the backup table, the restore arrow. Stephen kept the RustFS console link ("great").
- **One placement was wrong.** The run put the laptop and VM chips in the Platform frame; Stephen wants them in a footer (#32).
- **No bug report among the new items.** None of the ten reports a broken step, a stale page or a failed Reset. This is weak evidence: it may mean the built features work, or only that Stephen has not run them yet. The run's own list of what was not exercised in a browser still stands.
- **The center of gravity moved to the Live graph.** Five of the nine new ideas (16, 17, 20, 21 and part of 19) are about layout and readability of the graph, where the first 13 were mostly about correctness and setup. That is what a presenter asks for once the basics work.
- **Backlog growth:** ideas +69 percent and comments +32 percent in the day after a run that built 12 of the 13 (9 of them fully).

## 9. Effort to iterate from one idea to the next

| Stage | Person's effort | Claude's effort | Measured? |
| :-- | :-- | :-- | :-- |
| Put an idea in | One short message of 1 to 4 lines | 1 to 2 minutes to read the related code, write the idea with facts, open questions and related ideas, and commit. Ideas 14 to 22 came in 7 messages and each was committed 1 to 2 minutes after its message | Yes, from message and commit times; the cost of this stage was not separated |
| Build the whole list | 3 messages (save the prompt, "go, budget 150", "1") | About 40 minutes and about 23 USD for 12 ideas, an average of about 3 minutes and about 2 USD per idea built (ideas differ a lot in size) | Yes |
| Check the result | Not measured; still needed for a real browser check and for the decisions the run could not make | Screenshots and live runs of part of the steps | No |

**Reading.** On the machine side iteration is cheap: an idea goes in with one message and about a minute, and a list of 13 was built in under an hour. On the person side the cost that remains is checking and deciding, and this run did not reduce it. The deferred ideas are the ones that need exactly that.

**What was not tested.** There is no control run on the slow path of `CLAUDE.md` (one idea at a time, questions answered by the person, plan at High maturity before building). The run shows that free running is fast and cheap, not that it is as good. It replaced questions to the person by logged assumptions, and each assumption is a risk the person did not weigh.

**Next experiments.** A browser check run by Claude (or a short "look at this" list per idea) to cut the person's checking time; one idea built on the slow path for comparison; and building ideas 16, 20 and 21 (the graph layout), which share the same code, to see whether a connected group costs less per idea than the first 13.
