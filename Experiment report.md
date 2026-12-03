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

**The problem and the fix of each idea built on the branch** (read from `Branch ideas.md`, the plan folders and the commit messages; the branch does not contain Ton's later commit `42bbcb1`, so everything below is on it):

| # | Problem | Fix | Commit | Status |
| :-- | :-- | :-- | :-- | :-- |
| 1 | The page kept showing an old picture until a step was run (8 reports; the cause was never seen). | Visible age of the data, with an amber dot after 3 s. Answers apply in order, so an older one never overwrites a newer one. A fresh snapshot is taken when a step ends, and the page refreshes on focus. | `1862a60` | Built. Whether the bug is gone is unknown. |
| 2 | The Klio box looked "starting" when healthy, the arrow colors were unexplained, and step 6.2 waited silently. | The Klio box follows the pod state, a legend line explains the arrows, and the long step prints progress. | `9723244`, `ec11bdb` | Built |
| 3 | `age` was a hard requirement, an exported `KUBECONFIG` could send the server to another cluster, and `reset.sh` hid timeouts. | `age` is optional (the Klio key is skipped with a warning), the demo always uses `state/kubeconfig`, and Reset reports a timeout. | `5ce5064` | Built |
| 4 | Step 4.5 claimed "recovered to the second" without checking. | It prints `recovered_ok`, a true or false verdict on the recovered data, and "done" means one thing. | `ec11bdb` | Built |
| 5 | The PostgreSQL versions were typed in six or more places. | They live in `config.env`, step text and image lists are built from them, and `check.py` fails when one is typed elsewhere. | `07f65aa` | Built (part 1 of the upgrade work) |
| 6 | Steps had only a story title, and commands were one plain block. | A one-line `what` under every one of the 55 steps. Commands are colored by role (changes the cluster, checks it, plumbing), with a legend. | `0a72d54` | In part: the YAML and SQL editor is not built |
| 7 | The graph had no ObjectStore chip, and the RustFS console could not be reached. | An ObjectStore chip in the Platform strip and a console button (a port-forward started by the server). Machine chips, a disk badge, and CPU and backends on each instance box were added too. | `9723244`, `5a87b2b`, `3a316f6`, `2d2d107` | In part: Prometheus and Grafana are not built |
| 8 | Tab 5 did not show what an outage costs the application. | The app-writer reports its writes, failed attempts and last outage; the pill shows "writing" or "no writes for N s". | `92cb1cb` | Built |
| 9 | Reset was only on the Intro tab, always enabled, and confirmed by the browser's `confirm()`. | Reset sits in the top bar on every tab, is off when there is nothing to reset, and has an in-page confirm that Enter does not accept. | `e37701a` | Built |
| 10 | The Bash console blocked the screen. | The Bash and SQL consoles have a Minimize button and keep their shell. | `e37701a` | Built |
| 12 | The README and `CLAUDE.md` cited `../cnpg`, a folder that does not exist. | The references were removed and the script-to-tab mapping is marked as history. | `92b41f2`, `5ce5064` (README changes in both) | Built |
| 13 | The sibling "modern demo" had graph features this one lacked. | Phase 1: status words on boxes and a header line (`9723244`). Phase 2: CPU, backends and a disk badge (`5a87b2b`). Phase 3: writer counters (`92cb1cb`). Phase 4: an events card with the time since the demo started (`cc46955`). | as listed | Phases 1 to 4 built, phase 5 (a Metrics tab) not |

Built alongside the ideas: the render check (`92b41f2`), the consistency check `app/check.py`, and a refactor pass (`7ba1a07`). Not built: idea 11, the editor of idea 6, Prometheus and Grafana of idea 7, phase 5 of idea 13. On `main`, a later commit removed the numbers of ideas 7 and 13 phase 2 (section 12). Surprise from the run: on the test laptop a switchover (step 5.3) left the writer without writes for 10.0 s and a failover (step 5.2) for 6.9 s, one run each, cause not investigated.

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

- The ideas and their status: `Branch ideas.md` (section "Status after the /get-lucky run")
- One plan per built idea: `plans/<Idea_name>/README.md`
- The build order that was used: `Implementation plan.md`
- Stephen's comments and the findings: `COMMENTS.md`
- The prompt: `.claude/commands/get-lucky.md`
- The checks: `python3 app/check.py` and `node app/tests/render_check.js`

## 8. Status after the run: what Stephen added afterwards (2026-12-03)

| | At the start of `/get-lucky` | Now | Change |
| :-- | :-- | :-- | :-- |
| Comments (`COMMENTS.md`) | 31 (#1 to #31) | 41 (#1 to #41) | +10 |
| Ideas (`Branch ideas.md`) | 13 | 22 | +9 (one, idea 15, is merged into idea 6, so 8 separate new pieces of work) |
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
| Put an idea in | One short message of 1 to 4 lines | 1 to 2 minutes to read the related code, write the idea with facts, open questions and related ideas, and commit. Ideas 14 to 22 came in 7 messages and each was committed 1 to 2 minutes after its message. Measured from the session log with the assumed prices of section 5: about 2.3 USD for all nine (idea 14 and 15 together 0.46, ideas 16 to 19 together 0.78, idea 20 0.59, idea 21 0.19, idea 22 0.28), so about 0.25 USD per idea | Yes, from message and commit times and token counts; the windows are approximate |
| Build the whole list | 3 messages (save the prompt, "go, budget 150", "1") | About 40 minutes and about 23 USD for 12 ideas, an average of about 3 minutes and about 2 USD per idea built (ideas differ a lot in size) | Yes |
| Check the result | Not measured; still needed for a real browser check and for the decisions the run could not make | Screenshots and live runs of part of the steps | No |

**Reading.** On the machine side iteration is cheap: an idea goes in with one message and about a minute, and a list of 13 was built in under an hour. On the person side the cost that remains is checking and deciding, and this run did not reduce it. The deferred ideas are the ones that need exactly that.

**What was not tested.** There is no control run on the slow path of `CLAUDE.md` (one idea at a time, questions answered by the person, plan at High maturity before building). The run shows that free running is fast and cheap, not that it is as good. It replaced questions to the person by logged assumptions, and each assumption is a risk the person did not weigh.

**Next experiments.** A browser check run by Claude (or a short "look at this" list per idea) to cut the person's checking time; one idea built on the slow path for comparison; and building ideas 16, 20 and 21 (the graph layout), which share the same code, to see whether a connected group costs less per idea than the first 13.

## 10. Open topic: Git and GitHub as the record of what was implemented

**Question.** How should the repo record that an idea was implemented, what it means for the repo, and how can the tree be made readable for everyone? Where do the rules go so that Claude follows them without being asked?

### What the run left in Git (read from `bede330..7ba1a07`)

| Observation | Detail |
| :-- | :-- |
| What works | 16 commits, one idea (or part of one) each, in the order of the build plan. 11 of 16 have a body with Decision, Confidence, what Ran and what was NOT run. The "NOT run" line is the most useful part: it says what the commit does not prove. All 16 carry the `Co-Authored-By` trailer. |
| Subjects are long | Only 1 of 16 is 72 characters or less; the longest is 146. Most GitHub list views cut long subjects. |
| Ideas are bundled | 6 of 16 commits cover two or three ideas ("Ideas 2, 7 (part) and 13 (phase 1)"). One idea cannot be found with one `git log` query. |
| The link idea to commit is hand-written | The hash column in `Branch ideas.md` and the plan folders were typed by Claude. They stay true only while no one rebases or squashes. |
| Free text, not queryable | "Decision: implement as planned. Confidence: high" cannot be listed with a command. |
| Nothing on GitHub says it | There is no pull request, no issue per idea, no release note for the run. On GitHub the run is "19 commits ahead of `main`". I could not check for issues: `gh` is not installed. |
| A small hazard | One commit message writes `#7 #10 #12 ...` for comment numbers. GitHub turns `#7` into a link to issue or pull request 7. The same clash will hit idea and comment numbers in any new message. |
| All authors are Stephen | Git author is Stephen on all 30 commits since `bede330`; Claude appears only in the trailer. How GitHub shows that trailer was not checked. |
| A convention already exists | `main` has annotated tags `v1` to `v4`, each with a one-line description. The run has no `v5`. |
| The rules were not in the repo (fixed on 2026-12-03, see section 11) | `.gitignore` has `CLAUDE.*` (commit `dbaf7c4`), so `CLAUDE.md` and `app/CLAUDE.md` are not tracked. A fresh clone, a cloud session or a colleague does not get the rules on ideas, plans and commits. The only tracked Claude file is `.claude/commands/get-lucky.md`. |

### Ideas to make it readable

1. **One commit per idea, a short subject, the rest in trailers.** Subject: `idea 8: availability counts from the app-writer` (72 characters or less). Body: what changed for the person using the demo, why, what ran and what did not. Then git trailers, which are one line each and can be queried with `git log --format` and `git interpret-trailers`:
   `Idea: 8`, `Idea-status: built | partial | deferred`, `Part-of: 13 (phase 3)`, `Confidence: high`, `Verified: live | render-check | not-run`, `Co-Authored-By: ...`.
   Then `git log --grep '^Idea: 8'` lists everything done for idea 8, and one command can build the status table instead of a hand-typed hash column.
2. **A bundled change is split, or lists every idea in trailers.** Two ideas in one commit means two `Idea:` lines. Refactor passes and fixes get their own commit with a prefix (`refactor:`, `fix:`), as the run did, so they can be skipped when reading.
3. **One GitHub issue per idea** (title `Idea 8: availability counts`, label `idea`, plus `maturity:low|medium|high` and `status:built|partial|deferred`). The commit says `Closes #N` when the idea is built and `Part of #N` when only a stage is. A deferred idea stays open with a comment that gives the reason. GitHub then shows, with no extra file, which ideas are done, open or parked. Keep the idea file as the design text and put the issue link in it instead of the hash. To avoid the number clash, write comment numbers as `C7` (not `#7`) in messages.
4. **One pull request per run, merged with a merge commit.** The description is the final report (table of ideas, decision, tests, confidence, the low-confidence list). A merge commit keeps every hash valid, and `git log --first-parent main` then shows one line per run instead of 19 commits, while `git log --graph` still shows the detail. Squash and rebase merges break the hashes cited in the docs and the plans.
5. **An annotated tag and a release note per run** (`v5: ...`), as `v1` to `v4` do, with the list of ideas built, in part and deferred, and the measured cost and time. This is the "what does it mean for the repo" entry in one place.
6. **Branch names that say what they are.** `run/2026-12-02-get-lucky` for a free run and `idea/8-availability-counts` for a single idea; `stephen_get_lucky` says who, not what.
7. **A status table that is generated.** A short script (standard library) can read `Idea:` and `Idea-status:` from the log and print the table; the ideas file then does not need a hand-kept hash column. This is optional and adds a file to maintain.

### Where the rules go

| Where | What goes there | Why there |
| :-- | :-- | :-- |
| **`CLAUDE.md`, tracked** | The short rule (about eight lines): one idea per commit, subject format, the trailers, "never `#N` for comment numbers", split refactors, open or update the issue. | Every Claude session reads it, and a clone or a colleague gets it. It is only true for others once `CLAUDE.*` is no longer ignored: ignore `CLAUDE.local.md` and personal files instead. This is Stephen's decision (the file may have been ignored on purpose). |
| **A skill in `.claude/skills/`, tracked** | The long form: the commit template, trailer list, issue and pull request text, an example. | Loaded only when committing an idea, so `CLAUDE.md` stays short. |
| **`.claude/commands/get-lucky.md`, tracked, already there** | The run-specific part: one pull request at the end (only if Stephen allows it), the tag, the release note. | It applies to the run, not to every change. |
| **A `commit-msg` hook** (`.githooks/`, switched on once with `git config core.hooksPath .githooks`) or a Claude Code hook in `.claude/settings.json` | The hard checks: subject length, an `Idea:` trailer when the subject starts with `idea`, no `#N`. | A rule in a text file is a request; a hook is a check. The run's commits followed the written rules well, but a hook is what makes it automatic. |
| **`.github/`** | `ISSUE_TEMPLATE/idea.md`, `pull_request_template.md`, the label list; later a workflow that runs `check.py` and the render check on each pull request. | The record is then on GitHub, where everyone looks. A workflow is new infrastructure and needs Stephen's yes; it adds no dependency to the app (rule 3). |

**Suggested order.** (1) Stop ignoring `CLAUDE.md` and add the eight lines (the first half is done, `9578250`; the eight lines are not written yet). (2) Add the issue and pull request templates and the labels. (3) Open the pull request for `stephen_get_lucky` by hand (no `gh` here), merge with a merge commit, tag `v5`. (4) Add the hook once the format has been used for a few commits. (5) Only then consider the generated status table and the workflow.

**What I did not verify.** How GitHub renders the co-author trailer; whether issues or labels exist on the repo; whether `CLAUDE.*` was ignored on purpose; that a hook can be installed without a manual step on a fresh clone (`core.hooksPath` is a per-clone setting).

## 11. What the conversation of 2026-12-03 added

The day after the run was spent capturing ideas, measuring, writing the reports, and correcting course. About 20 messages from Stephen, 68 API calls and about 5.2 USD (assumed prices, up to the writing of this section), all on `claude-sonnet-5-5`. 14 commits on the branch (this one included), none of them app code: ideas, comments, reports, `.gitignore` and the `CLAUDE.md` files.

**What was done**

| What | Result |
| :-- | :-- |
| Nine new ideas and ten new comments | Ideas 14 to 22, comments #32 to #41, each recorded within 1 to 2 minutes of the message, about 0.25 USD per idea (section 9). Idea 15 merged into idea 6. |
| Cost and time of the run | About 40 minutes and about 23 USD. The run's own estimate of 85 USD had been wrong by about 3.5 times. |
| Experiment summary and report | Written, then extended with the origin (Ton's vibe-coded repo), the end goal (effort to iterate from one idea to the next) and the effort per idea. |
| Git and GitHub as the record | Section 10. The first action from it: `.gitignore` no longer ignores `CLAUDE.*` (only `CLAUDE.local.md` and `CLAUDE.md.*`), and `CLAUDE.md` and `app/CLAUDE.md` are tracked and pushed (`9578250`, branch `stephen_get_lucky`, never `main`). |

**Two corrections, and what they show about working this way**

1. **A request read too literally: "open a pull request and accept".** Claude could not do it (`gh` is not installed), said so, and gave the manual route. Stephen then asked to change `/get-lucky` so a run opens and merges a pull request. Claude made the edit, flagged the risk that a run with no one to ask would merge its own work, and Stephen withdrew the request ("I don't want PR and main"). The edit was reverted and `git diff` showed no difference from the committed prompt. *Cost of the misunderstanding:* a few minutes, no side effect on `main`. *Lesson:* a request that changes what a prompt may do to `main` is the kind to read back before editing, and the guard rails (never push `main`, no PR) were worth having in the file.
2. **An answer recorded that was a mistake: "q1. b".** The message had no letters to match. Claude read it as the API key option for the AI helper (idea 18), recorded it in `COMMENTS.md`, the ideas file and the report, and wrote "to confirm" each time. Stephen later withdrew it ("it was a mistake") and Claude reopened the question in one commit across three files. *Cost:* one commit. *Lesson:* record an ambiguous answer as open until confirmed, in one place, and not as a decision spread over several files. The "to confirm" tag made the correction cheap, but not free.

**What the day adds to the conclusion**

- **The capture side of iteration is cheap and now measured**: a minute and about a quarter of a dollar per idea, and the cost of mistakes is a commit when decisions are marked as assumptions.
- **The risk moved from the code to the instructions.** On the build run the risks were untested features. On this day they were ambiguous instructions: "accept", "q1. b". Both were caught by Stephen, not by a check.
- **The record in Git is now a design question, not a habit.** The run left a good trail inside commit bodies, but not one a person or GitHub can query. Section 10 lists what to change, and the tracked `CLAUDE.md` is the first step.
- **The backlog is still 22 ideas, none of the nine new ones built.** The next experiment on cost per idea is building 16, 20 and 21 together.

## 12. What happened on `main` (found 2026-12-03, after section 11 was written)

While moving the general ideas to `main`, `git fetch` showed that `origin/main` had moved: it was 20 commits ahead of the local `main`.

| Fact | Detail |
| :-- | :-- |
| The run reached `main` | `origin/main` contains the run's commits up to `7ba1a07`, in a straight line, with the same hashes. So the hashes cited in the plans and the ideas file are valid on `main`, and the "use a merge commit so the hashes stay valid" advice of section 10 turned out to be unnecessary for a fast-forward. Who pushed them was not checked. |
| One more commit on top | `42bbcb1`, author Ton Machielsen, 2026-12-03 11:58, "Polish Stephen's improvements" (it also carries the `Co-Authored-By: Claude Sonnet 5.5` trailer). |
| What it removed | The CPU and backends numbers, the Laptop and Docker VM chips and the disk badge, and the code and checks that fed them (ideas 7 and 13, phases 1 and 2). |
| What it added or fixed | Floating, movable consoles (the shell starts the user's own shell), known database logins shown on the Intro page, a "Deploy the full platform" button on the Platform tab, a `watch` option so step 2.2 refreshes until the cluster is stable, two-line event rows, an up-front `age` check with the reason, and a fix of step 6.2 (no echo loop, `smartShutdownTimeout 5`, pod stop from 182 s to 7 s with a client connected). |
| Not on `main` | Everything after `7ba1a07`: ideas 14 to 22, comments 32 to 41, the two experiment documents, the tracked `CLAUDE.md` files. Only the general ideas were added to `main`, in `Ideas for improvement.md` (`607df7e`, local, not pushed). |

**What this adds to the evaluation of the final product.**

- **Part of the run's output was cut within a day.** The numbers about the machine and the instances (idea 7 machine stats, idea 13 phases 1 and 2) were removed by a human reviewer, with the message "trimmed stats". The reason is not stated. So "the Live graph shows more" holds for the run's branch, not for `main`.
- **The reviewers disagree, or the later one wins.** Stephen's comment #32 asked to move the Laptop and VM chips to a footer; the commit on `main` removed them. Idea 16 on `main` now carries a note that part (a) has nothing to move.
- **The run's step 6.2 progress loop was replaced** by a change that removes the cause of the wait (the shutdown timeout) instead of printing progress during it. That is a better fix than the run's, and it came from the person who looked at the step.
- **Effort of the review.** One commit by one person, time not known. The run's 12 ideas were built in 40 minutes; the review cut part of them and fixed one step. That is the "checking and deciding" cost of section 9, now with a first example.
- **Not known:** which of the run's other features survived untouched in use; only the commit message was read, not the diff in full.

## 13. Thoughts for future work

Two open questions from 2026-12-03. Each is recorded as an idea (23 and 24 in `Branch ideas.md` and, being general, on `main`), with the facts behind it.

**1. Where is the document that gives the storyline of the demo, and how does it evolve?**

- **Finding:** there is none. The story is spread over the README (the "What you do" table and the presenter order with minutes), the `lede` and step titles in `app/content*.py`, the Intro page built from the tabs, and one line of writing advice in `app/CLAUDE.md`. Nothing states the audience, the message of each tab, or what to watch in the Live graph at each point.
- **Why it matters for the experiment:** the free run could add, reorder and remove things (Ton's later commit removed some) with no document to say whether the story got better or worse. The ideas files judge a change by its cost and risk, not by what it does to the story.
- **Proposal (idea 23):** one `docs/storyline.md` (audience, promise, the arc tab by tab, the moment that should land, minutes, hand-overs); a "Story impact" note on every idea; the storyline changed in the same commit as any change to the story; a check in `app/check.py` that every tab and step appears in it; the presenter, not Claude, reads the story again after each batch of ideas.
- **A test for the next experiment:** give Claude the storyline and the idea list, and see whether it picks, orders and rejects ideas differently than it did without it.

**2. How are best practices reused: graphics, titles, naming, animation, layout, flow, performance, caching, interoperability, Git commits, comments and ideas?**

- **Finding:** each of these has a practice in this repo, but none is written down as one, and none is shared with the other demos on the same machine (`cnpg-playground`, `demo_cnpg_kind`, `demo_cpng`, the workshops; names only, not examined) or with the modern demo studied for idea 13.
- **Proposal (idea 24):** one short note per topic (rule, example, where it is used) behind a pointer from `CLAUDE.md`; a skill for the procedures that repeat (capture an idea, write a `version.md` entry, commit); a check wherever a practice can be checked; a decision made twice in two repos is written down once. Start where evidence exists: the storyline, the animation and legend vocabulary, committing to Git, registering ideas.
- **Two topics are worth a measurement before a note:** performance (the 1 to 1.4 ms of `/api/state` was measured once and there is no budget or benchmark) and caching (the stale-page bug is behaviour of a cache that was mitigated but never diagnosed).
- **Open:** where shared practices live (this repo or a shared one), and whether other repos copy them or refer to them.

**What this adds to the experiment's end goal.** Iterating from one idea to the next is cheap once there is a list; the next cost is judging each idea against something stable. The storyline is that something for the demo, and the practice notes are that something for how the work is done.
