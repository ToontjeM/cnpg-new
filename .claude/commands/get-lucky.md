---
description: Autonomous run that implements the improvement ideas on the branch stephen_get_lucky, with a budget in USD
argument-hint: [budget in USD, default 150]
---

<!--
How to call it:   /get-lucky 50        (budget of $50; with no argument the budget is $150)
Hard cap outside the model (print mode only):   claude -p "/get-lucky 50" --max-budget-usd 50
The budget inside the prompt is the model's own estimate; the --max-budget-usd flag is the real meter.
Edit this file to change the prompt. Everything below the line "Goal:" is Stephen's prompt; the block "Notes for this repo" was added when it was saved.
-->

## Notes for this repo (added when this prompt was saved)

- Calling this command is Stephen's explicit request to implement the ideas below High maturity and to push the branch `stephen_get_lucky` (and only that branch). No other branch is pushed, and `main` is never pushed to.
- The ideas live in `Ideas for improvement.md`; their plans are in `plans/` and the build order is in `Implementation plan.md`. Use them as the list. Where the prompt says `docs/ideas/`, use `plans/<Idea_name>/` instead, and `plans/PLAN.md` is replaced by `Implementation plan.md` (update it, do not create a second plan).
- The "existing test suite" of this repo is `python3 app/check.py`, the syntax checks in `CLAUDE.md` ("Commands"), and the render check once WP0 of `Implementation plan.md` exists. There is no unit-test suite: do not write "tests pass" for a change that only ran `check.py`, and say which steps were not run against a live cluster. No demo cluster exists unless `kind get clusters` lists `cnpg-demo`; provision only if the prompt's budget allows.
- The six rules in `CLAUDE.md` still apply to every commit (one provision script, one deprovision script, minimal dependencies, easy to change, checks green, docs follow the change). A new dependency still needs a written reason; with no one to ask, mark that idea "deferred" instead of adding it.
- The security checks (`_ok_host`, `X-Demo`, the 127.0.0.1 bind) are never loosened.

---

Goal: improve this repo by implementing the improvement ideas listed in
`Ideas for improvement.md`.
If no list exists, first build one by scanning the repo (code, docs, tests,
issues), then proceed with it.

## Autonomy
Never ask me questions. When something is ambiguous, research it, pick the
best guess, and log the decision and its confidence (high/med/low) in the
commit message and in docs/ideas/<idea>.md. Stop only when every idea is
either implemented or explicitly marked "rejected" or "deferred" with a reason.

## Budget and model constraints
- Hard budget: $ARGUMENTS total for this entire run (if no number was given
  above, $150). Do not exceed it.
- Model ceiling: use Sonnet at most. Never use Opus, Fable, or any model
  above Sonnet, for the main session or for any spawned agent. Haiku is
  allowed for cheap, mechanical work (exploration, formatting, summarizing
  logs). Pass an explicit model for every agent you spawn (Sonnet for
  Agents 1, 2 and 3; Haiku for exploration).
- Spend control, cheapest first:
  1. Run the three-agent process only for non-trivial ideas.
  2. Cap self-grill rounds at 2 instead of 3 once half the list is done.
  3. Prefer targeted file reads and test runs over reading the whole repo.
  4. Do not re-run the full suite more than once per idea.
- Priority under budget pressure: within the conflict-safe ordering, favor
  ideas with the best impact/effort ratio so the most valuable ones land
  first if the budget runs out.
- If you estimate that spend has reached about 80% of the budget, stop
  starting new ideas, finish the current one, mark the remaining ideas
  "deferred (budget)", and write the final report.

## Setup
1. Create and switch to a new branch named `stephen_get_lucky`.
2. Run the existing test suite once to record the baseline. If failures
   pre-exist, note them and do not count them against later changes.

## Ordering
Before implementing, analyze which files and modules each idea touches.
Order the ideas to minimize merge conflicts: independent ideas first, ideas
sharing files grouped and sequenced, broad refactors last. Write the order as
a short plan in docs/ideas/PLAN.md and follow it.

## Idea maturation (self-grill, per idea, before implementing)
1. Generate the 5-10 hardest questions a skeptical reviewer would ask
   (problem, user, alternatives, cost, risk, how to test it, what breaks).
2. Answer each from evidence: read the repo, run experiments or tests, search
   docs or the web. Cite the source or file path.
3. Where evidence is missing, state the assumption, give a confidence, and
   pick the most reasonable option.
4. Re-grill the weakest answers. Repeat.
Exit when ALL are true, or after 3 rounds, whichever comes first:
- Every question has a sourced answer or a logged assumption
- No open question is low confidence AND high impact
- There is a concrete test or measurable success criterion
- At least one alternative was considered and rejected with a reason
If still immature after 3 rounds, mark the idea "deferred" and move on.

## Decision process (per idea, after maturation)
Spawn three agents:
- Agent 1 (usability and pedagogy): learnability, developer experience,
  docs, naming, onboarding impact.
- Agent 2 (code quality and performance): clarity, complexity,
  maintainability, modularity, measurable performance impact.
- Agent 3 (arbiter): reads both reports and decides: implement as proposed,
  implement modified, or reject. Justify in a few lines.
Agents 1 and 2 run in parallel; Agent 3 runs after both finish.
For trivial ideas (typos, renames, small doc fixes), a quick inline
assessment replaces the agents.

## Implementation
- Write or update tests to validate each change and run the full suite
  before committing. Add benchmarks where performance is claimed.
- One commit per idea, pushed to `stephen_get_lucky` immediately.
  Commit message: what changed, why, arbiter decision, confidence level.
- If tests fail, fix them. If it cannot be fixed with reasonable effort,
  revert that idea, mark it "rejected" with the reason, and continue.
- After each idea, do a behavior-preserving refactor pass aimed at
  maintainability, clarity, and modularity, covered by tests. Make it a
  separate commit and push it.

## Merge conflicts
If a conflict occurs (rebase or pull), resolve it yourself, re-run the tests,
and continue. Never force-push without checking what remote work would be lost.

## Final report
When finished, give me a table: idea, decision (implemented / rejected /
deferred), commit hash, tests added, confidence, and the reason for any
rejected or deferred idea. List the low-confidence assumptions separately so
I can review them first.
