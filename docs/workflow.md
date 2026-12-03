# Idea workflow

Read this before you write, plan, grade, merge or build an idea. A comment or a suggestion is an idea at maturity "Not started". The branch rules (one objective, squash merge, `version.md`) are in `CLAUDE.md`.

## Two idea files

| File | Lives on | Holds |
| :-- | :-- | :-- |
| `Branch ideas.md` | every branch that carries work (its own content on each) | Every comment, suggestion and idea raised while that branch is checked out, each with a maturity level and a scope. Its first lines state the branch's objective, impact on the demo and idea(s). |
| `Ideas for improvement.md` | `main` (a branch carries a copy brought in from `main`; edit it only on `main`) | The general ideas: they make sense whatever any branch is trying to do. |

`COMMENTS.md` is the history of comments #1 to #41; it takes no new items.

## From comment to idea

1. **Write it** in `Branch ideas.md` on the checked-out branch (`git branch --show-current`): a numbered table row and a section (what it is, the sources, what it would cost, what is decided) with a maturity level.
2. **Judge the scope** against the branch's objective and write it in the row's "Scope" cell. *Branch*: it only makes sense for what this branch tests (its process, experiment or reports); it stays here, numbered `B1`, `B2`. *General*: it is worth doing on `main` whatever the branch does (a change to the demo, its setup or its docs). When the scope is unclear, ask the developer in one line.
3. **Add a general idea to `main`** with a commit that touches only `Ideas for improvement.md`, made in a worktree so the checked-out branch stays as it is: `git worktree add <scratch dir> main`, edit and commit there, `git worktree remove`. The message names the idea and the source branch. Push `main` only when the developer asks.
4. **Number and phrase it for main.** The idea takes the next free number in that file and the branch row says "main idea N". The file keeps one table (number, idea, kind, size, source, needs a decision, plan maturity) and one section per idea. A commit hash appears there only when that commit is on `main`. When something on `main` changes what an idea assumes, the idea says so.

## Plans and maturity

An idea's plan is `plans/<Idea_name>/README.md` (research notes beside it as `research.md`), created when work on the plan starts: an idea without a folder is "Not started". The plan folder is the only place that holds an idea's plan. `Implementation plan.md` is an index (build order, dependencies, what packages share, one row per package linking to its plan folder) and holds no plan text. The level sits in the "Plan maturity" column of the idea's table and on the first line of its plan (`**Maturity: Low.**`). Raise it when its definition is met, never to unblock work.

| Level | Meaning |
| :-- | :-- |
| Not started | A comment or a one-line idea. No findings, no plan folder |
| Low | Findings and options are written, decisions are open with the developer, or the plan folder holds only a stub. A row in `Implementation plan.md` does not raise it |
| Medium | The plan folder exists. The decisions are settled with the developer (grilling or research) and recorded with a date. Line items and verification are drafted, some points still open and listed |
| High | Every line item has a binary "done when", the verification is written first, risks are listed, no decision is open, and the developer has read the plan |

**What to do at each level**

1. **Not started or Low:** run the `grilling` skill on that idea, one idea at a time (rounds of numbered questions, each with a recommended answer; the developer decides, you look up the facts). Run the `research` skill first when sources can answer a question, and cite them. Write the answers into the plan folder with the date. Implement nothing.
2. **Medium:** close the open points, one question at a time, until the plan is High.
3. **High:** implement, following the plan's line items, one commit per line item. A feature ready to build has one file per step: objective, context, out of scope, verification written first, line items that each end in a checkable "done when", overall success.
4. **Below High:** implement only when the developer asks for it in so many words. The plan and the commit message say it was built at maturity X on their request and which decisions were still open.

**When research or grilling ends, or the developer asks for a build below High**, update in this order, in the same commit: (1) the plan folder: decisions with date, line items, verification, open points; (2) `Implementation plan.md`: only the index row, the order and the dependencies, when the plan changed them (the line items stay in the plan folder); (3) `Branch ideas.md`: the maturity and any fact the plan proved wrong.

**After each plan, evaluate the other ideas against it,** and say in the commit message what changed or that nothing did:

- *Merge* two ideas whose plans touch the same files and data and would be built and reviewed together. The merged row says "merged into N"; numbers stay stable.
- *Split* an idea whose plan is too large to review as one change.
- *Refine* the text, sizes and dependencies of the other ideas and work packages that rely on a fact the new plan changed.

## When an idea is built

In the commit that builds it (and so in the branch's pull request): remove its row, then its section, then every pointer to it in other ideas of `Branch ideas.md` (a row left behind makes a built idea look open); delete its plan folder and its row in `Implementation plan.md`. An idea built in part keeps its row and section, and its plan folder cut to what is open, with its size, maturity and "State" cells saying what is built. After the merge, remove it from `Ideas for improvement.md` the same way, in a commit on `main`.
