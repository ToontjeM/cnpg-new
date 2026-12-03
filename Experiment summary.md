# Experiment summary and conclusion

Branch `stephen_get_lucky`, run of 2026-12-02, summary of 2026-12-03. The long version, with every table and the evidence, is `Experiment report.md`.

## Context and the question

**Origin.** The repo started as a vibe-coding experiment by Ton: a CloudNativePG demo built with an AI assistant. Stephen took it, ran through the whole demo, and dumped comments and ideas about what works, what does not and what could be improved from their own experience (31 comments, turned into 13 ideas). Claude's way of implementing ideas was also changed: rules in `CLAUDE.md` (an ideas file, one plan per idea, a maturity level, a questioning round before building anything below High maturity). Then Claude was left to run freely over the whole list, to see the result.

**The end goal.** How much effort does it take to iterate from one idea to the next without spending much time? That means two things: what it costs a person to put an idea in, and what it costs (time, money, attention) to get it implemented and checked.

**Sub-questions.** Which ideas does Claude pick when left alone, how much did the demo improve, and how refined is the result?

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

## Effort to iterate from one idea to the next

| Stage | Person's effort | Claude's effort | Measured? |
| :-- | :-- | :-- | :-- |
| Put an idea in | One short message of 1 to 4 lines, no structure needed | 1 to 2 minutes to read the code it touches, write the idea with facts, the open questions and a link to related ideas, and commit (7 messages, 9 ideas, 2026-12-03). About 2.3 USD for all nine, about 0.25 USD each (assumed prices) | Yes, from message and commit times and token counts; the windows are approximate |
| Build the whole list | 3 messages: save the prompt, "go, budget 150", "1" (take over a second run) | About 40 minutes and about 23 USD for 12 ideas: on average about 3 minutes and about 2 USD per idea built (an average, the ideas differ a lot in size) | Yes, from git and the session logs |
| Check the result | Not measured. This is where the person is still needed: a look in a real browser, the decisions the run could not make (17 to 18, the editor, Prometheus), the stale-page bug | Screenshots and live runs of part of the steps | No |

**Reading.** Capturing an idea costs about a minute of Claude and seconds of the person, and building a list of 13 cost about 40 minutes. What the experiment did not shorten is the person's checking and deciding. The ideas that stayed unbuilt are the ones that need exactly that.

**What was not tested.** There is no control run. Nobody compared this free run with the slow path in `CLAUDE.md` (one idea at a time, questions answered by the person first, plan raised to High before building). So the experiment shows that free running is fast and cheap, not that it is as good as the slow path. Part of the speed comes from replacing the questions to the person by logged assumptions, and each assumption is a risk that was not weighed by the person.

## After the run

Stephen added 10 comments (31 to 41) and 9 ideas (13 to 22), none built yet. Five of the comments react to what is now on screen (placement of the machine chips, writer and pooler as pods, backups in the object store, the restore arrow), one placement was wrong (machine chips belong in a footer), and the RustFS link was called great. None of the ten reports a broken step. The focus moved from correctness and setup to layout and readability of the Live graph.

## Git and GitHub as the record (open topic)

The run left 16 commits, one idea (or part of one) each, 11 of them with Decision, Confidence, what ran and what was NOT run. That is a good trail, but only a person reading the commits can use it: subjects are long (1 of 16 is 72 characters or less), 6 of 16 bundle several ideas, the idea-to-commit link is a hash typed by hand, and GitHub shows no pull request, issue or release for the run. The rules for ideas and commits were not even in the repo, because `.gitignore` ignored `CLAUDE.*`.

Done on 2026-12-03: `.gitignore` now ignores only `CLAUDE.local.md` and `CLAUDE.md.*`, and `CLAUDE.md` and `app/CLAUDE.md` are tracked and pushed to `stephen_get_lucky` (`9578250`). Proposed, not done: short subjects plus trailers (`Idea:`, `Idea-status:`, `Confidence:`, `Verified:`), one issue per idea, one pull request per run merged with a merge commit, a `v5` tag, and a commit-msg hook so the rules are checked and not only requested. Details in section 10 of the report.

## What the day after the run showed (2026-12-03)

- **Two misunderstandings, both caught by Stephen and both cheap to undo.** "Open a pull request and accept" led to a change of the `/get-lucky` prompt that was withdrawn and reverted (no effect on `main`). An unlettered answer "q1. b" was recorded as an assumption marked "to confirm" and later withdrawn in one commit. The risk had moved from untested code to ambiguous instructions.
- **Practical rule:** record an ambiguous answer as open until it is confirmed, and read back any request that changes what a prompt may do to `main`.
- **Cost of the day:** about 5.2 USD and 68 API calls for about 20 messages, no code.

## What happened on `main`

`origin/main` contains the run's commits up to `7ba1a07` (same hashes, straight line) plus `42bbcb1` by Ton Machielsen. That commit removed the CPU, backends, machine chips and disk badge (the "numbers" part of ideas 7 and 13), and added floating consoles, known logins, a "Deploy the full platform" button and a faster step 6.2. Ideas 14 to 22 and the experiment documents are not on `main`; only the general ideas were added there, in `Ideas for improvement.md`. Details in section 12 of the report.

## Future work (open thoughts of 2026-12-03)

- **Where is the storyline of the demo, and how does it evolve?** There is no such document: the story is spread over the README, the tab and step texts in `app/content*.py`, and the Intro page. Idea 23 proposes one `docs/storyline.md`, a "Story impact" note on every idea, and a check that tabs and steps appear in it.
- **How are best practices reused** (graphics, titles, naming, animation, layout, flow, performance, caching, interoperability, Git commits, comments and ideas)? Each has a practice here, none is written down or shared with the other demos. Idea 24 proposes short notes per topic, a skill for the repeating procedures, and checks where possible. Performance and caching need a measurement first.
- Both are recorded as ideas 23 and 24 and described in section 13 of the report.

## Conclusion

1. **Free running works for well-bounded work.** With a ranked list, rules in the repo and a check suite, 12 of 13 ideas were built (9 fully) in 40 minutes for about a sixth of the budget, and the checks were green at the end.
2. **It cannot replace looking.** The parts that needed a person are exactly the unproven ones, and the experiment left them unproven.
3. **The result is a better base, not a finished product, and a reviewer already trimmed it.** Within a day `main` received the run's commits and one more commit (Ton Machielsen, `42bbcb1`) that removed the CPU, backends, machine chips and disk badge and replaced the run's step 6.2 progress loop by a fix of the cause (section 12 of the report). The feedback after the run refines it (layout, placement, labels) and does not reject it. That is the outcome a good first pass should have.
4. **Trust the logs, not the self-report.** Cost, confidence and "verified" claims must come from the git history, the session logs and the checks.
5. **On the end goal: iteration is cheap on the machine side and not yet cheap on the person side.** An idea goes in with one message and a minute; a list of 13 is built in under an hour. The remaining cost is checking in a browser and taking decisions, and nothing in this run reduced it. The next step to test is a cheaper way for the person to check (for example, a browser check run by Claude, or a short list of "look at this" items per idea) and a control run on the slow path.
6. **Mistakes in instructions, not in code, were the risk on the second day.** Marking decisions as assumptions made them cheap to withdraw; confirming ambiguous answers before recording them would make them free.
7. **Next time**: count cost from the logs during the run, require an independent review for every idea that touches `/api/run` or the consoles, and say what to do when another run is editing the same files.
