# CloudNativePG Studio

A GUI-driven CloudNativePG demo on a local kind cluster. Every step shows the exact command, the user can edit it, and the server runs it. A Live cluster panel shows what Kubernetes does about each command. Running it: README.md. Authoring steps: `app/CLAUDE.md` (loads when you work under `app/`).

The original script-driven demo is no longer available (it is not in this repo and there is no sibling folder for it); README.md keeps its script-to-tab mapping as history. Do not point a new reference at a folder outside this repo.

## Rules

Every change keeps all six true. A change is done when its "Done when" cell holds.

| # | Rule | Done when | Skill |
| :-- | :-- | :-- | :-- |
| 1 | One script provisions everything the demo needs: `00-provision.sh` | on a machine with the prerequisites it ends with the UI answering on :8090, with no manual step, and it is safe to re-run | `diagnosing-bugs` when it fails |
| 2 | One script removes it: `99-deprovision.sh` | afterwards `kind get clusters` no longer lists `cnpg-demo`, `state/` is empty and nothing listens on :8090. `keys/` (Age key pair) and the Docker image cache are kept on purpose and the script says so | |
| 3 | Dependencies stay minimal | the server imports the Python standard library only, the page has no framework, bundler, build step or CDN script (xterm is vendored in `app/static/vendor/`), the host needs only what README.md lists. A new dependency comes with a written reason and the developer's yes | `research` (cite sources) |
| 4 | Code is easy to read and change | a name, version or port lives in one place (Where to change what), a change touches the module that owns it, no copy of a value that another file already holds | `simplify` after each change, `codebase-design` for module boundaries |
| 5 | Tests run automatically | each behaviour change comes with a test that fails without it, and the whole pack is green (Commands) | `tdd`, `diagnosing-bugs` for a red test, `security-review` for anything that puts cluster data into markup |
| 6 | Docs follow the change | README.md (running the demo), README_DEV.md (changing it), version.md and CLAUDE.md state what is now true, in the same commit; `app/tests/test_docs.py` is green | `writing-for-agents` for CLAUDE.md files, `code-review` before the commit |

There is no unit-test suite yet. Do not write "tests pass" for a change that only ran `check.py`: say what ran and what did not (for example "step 5.3 not run against a live cluster").

## Branches and how a change reaches main

**One branch, one objective.** Every branch has a clearly defined impact on the demo, an objective and the idea or ideas attached to it, ideally one idea per branch. These three lines are the first lines of the branch's `Branch ideas.md`, and they are written before the first commit:

- **Objective:** one sentence on what the branch is for.
- **Impact on the demo:** what someone running the demo sees or can do differently when the branch is merged, in terms they can observe.
- **Idea(s) attached:** the numbers from `Ideas for improvement.md`. More than one idea only when they cannot be built or reviewed apart; say why. An experiment branch can name an experiment as its objective.

If the work drifts to a different objective, start a new branch for it. Name a branch after its idea (for example `idea-8-availability-counts`).

**Merge by squash.** `origin` is the GitHub remote of this repo. A branch reaches `main` through a pull request merged with **squash and merge**, so `main` has one commit per branch and the pull request reads as one story. Commits on the branch can be as small as is useful (one per line item). The squash commit message is the branch's `version.md` entry (see below) plus a line `Idea: N`. Do not push, force-push or open a pull request unless the developer asks. The one exception is `Ideas for improvement.md`, which is committed straight to `main` (see "Two idea files").

## version.md: what changed, in plain words

`version.md` at the root of the repo is the history of the demo for a person who has not followed the work. Newest first. The first entry is the branch in progress.

**At each commit**, review what the commit changed and update the branch's entry at the top of `version.md` in the same commit. If nothing in the entry changes, say "version.md: no change" in the commit message, so the review is visible. The entry has:

- **Goal:** why this branch exists.
- **Impact on the demo:** what someone running the demo sees or does differently.
- **Big changes:** three to seven bullets; each says what changed and why it matters, with the idea number. Mechanics (file names, function names) stay in the commit.
- **Not done or not verified:** what was skipped, deferred or never run against a live cluster.

Write it so that goal and impact come before mechanics, with no commit hashes (a squash changes them), and with numbers only when they were measured. Small changes (a typo, a refactor with no visible effect) do not get a bullet. Before the squash merge, change the heading from "In progress: <branch>" to the date and a title. If two branches both edit the top entry, keep both entries, newer on top.

## Two idea files: the branch's and main's

| File | Lives on | Holds |
| :-- | :-- | :-- |
| `Branch ideas.md` | every branch where work happens (its own content on each) | Every comment, suggestion and idea raised while that branch is checked out, each with a maturity level. Its first lines state the goal of the branch. |
| `Ideas for improvement.md` | `main` only (a branch carries a copy, brought in from `main`; never edit the copy on a branch) | The ideas that are general: they make sense whatever any branch is trying to do. |

**Flow for every comment, suggestion or idea.**

1. Write it in `Branch ideas.md` on the checked-out branch (`git branch --show-current`): a table row and a section, numbered, with a maturity level (definitions below). `COMMENTS.md` is no longer used for new items: it stays as the history of comments #1 to #41 and is not updated.
2. Evaluate it against the goal written at the top of `Branch ideas.md`, and write the verdict in the row's "Scope" cell. **Branch:** it only makes sense for what this branch is testing (its process, its experiment, its reports). **General:** it would be worth doing on `main` regardless of the branch, for example a change to the demo, its setup or its docs. When in doubt, ask the developer in one line.
3. A general idea is also added to `Ideas for improvement.md` on `main`, and that commit is made on `main`: use a git worktree so the checked-out branch is not touched (`git worktree add <scratch dir> main`, edit and commit only `Ideas for improvement.md` there, then `git worktree remove`). The commit message says which idea was added and from which branch. Do not push `main` unless the developer asks.
4. Main's file keeps its own table (number, idea, kind, size, source, whether it needs a decision, plan maturity) and one section per idea. A new idea gets the next free number in that file; the branch row then says "main idea N". Name a commit hash there only when that commit is on `main`. Say in the idea when something on `main` changed what it assumes.
5. A branch-only idea stays in `Branch ideas.md` only, numbered `B1`, `B2`.

This replaces the earlier rule that ideas are written on the active branch only and never copied to `main`: the developer asked for the main file on 2026-12-03.

## From idea to plan

1. Every comment, suggestion or idea from the developer starts as a numbered row and section of `Branch ideas.md` (what it is, the sources, what it would cost, what is decided) with a maturity level. There is no separate comments file; see "Two idea files" below.
2. Plan an idea in a `/grill-me` session (the user types it; it runs the `grilling` skill): rounds of numbered questions, each with a recommended answer; the user decides, you look up the facts yourself.
3. Save the result in `plans/<Idea_name>/`, named after the feature. Its `README.md` grades the plan's maturity (To be started, Started needs answers, Fully planned; definitions in `plans/README.md`). A feature ready to build also has one file per step: objective, context, out of scope, verification written first, line items that each end in a checkable "done when", overall success.
4. When a grade changes, update the folder README, the `plans/README.md` index and the "Plan maturity" column of the ideas table together.
5. When an idea is built, update `Branch ideas.md` in the same PR (or the same commit for docs only) so the file says it is done. Start with the table at the top: remove the idea's row (a row left behind makes a built idea look open), then its section, then every pointer to it in other ideas (say it is built, see `version.md`). Remove its folder in `plans/` and its row in `plans/README.md`, and add its `version.md` entry. An idea that is only partly built keeps its row and its section, cut to what is still open, with its size and plan maturity cells updated to say what is built.

## Ideas, plans and their maturity

Every idea in `Branch ideas.md` has a plan in `plans/<Idea_name>/README.md` (one folder per idea; research notes go in the same folder as `research.md`). The folder is created when work on the plan starts, so an idea without a folder is "Not started". `Implementation plan.md` is the combined build order of all ideas; the plan folders are where each idea is worked out.

**Maturity.** Each idea carries one level, in the "Plan maturity" column of the table in `Branch ideas.md` and on the first line of its plan (`**Maturity: Low.**`). Raise it only when the definition is met, never to unblock work.

| Level | Meaning |
| :-- | :-- |
| Not started | A comment or a one-line idea. No findings, no plan folder |
| Low | Findings and options are written, decisions are open with the developer, or the plan folder holds only a stub. A draft work package in `Implementation plan.md` does not raise it |
| Medium | The plan folder exists. The decisions are settled with the developer (through the grilling or the research) and recorded with a date. Line items and verification are drafted, some points still open and listed |
| High | Every line item has a binary "done when", the verification is written first, risks are listed, no decision is open, and the developer has read the plan |

**What to do at each level.**

1. **Not started or Low:** run the `grilling` skill with the developer on that idea, one idea at a time, until its open decisions are answered. Use the `research` skill first when a question can be answered from sources (cite them). Write the answers into the plan folder with the date. Do not implement.
2. **Medium:** close the open points, one question at a time, until the plan is High.
3. **High:** the idea may be implemented, following the plan's line items, one commit per line item.
4. **Implementing below High** only when the developer asks for it explicitly (their words, in the conversation). Say in the plan and in the commit message that it was built at maturity X on their request, and which decisions were still open.

**When research or grilling ends, or the developer asks to implement below High,** update the files in this order, in the same commit:

1. The plan folder: decisions settled (with date), line items, verification, open points.
2. `Implementation plan.md`: the work package of that idea. Replace the "defaults taken" it assumed by what was settled, and fix its line items and "done when".
3. `Branch ideas.md`: the idea's maturity, and any fact the plan proved wrong.

**After each plan, evaluate the other ideas against it** before moving on:

- **Merge** two ideas when their plans touch the same files and the same data and would be built and reviewed together. Keep the numbers stable: the merged row says "merged into N" and the work package table in `Implementation plan.md` is updated. Do not renumber.
- **Split** an idea when its plan is too large to review as one change.
- **Refine** the text, sizes and dependencies of the other ideas and work packages when the new plan changes a fact they rely on (a new field in the state, a new file, a decision that settles a shared question).
- Say in the commit message what was merged, split or refined, or that nothing needed to change.

When an idea is built, delete its plan folder, its section in `Branch ideas.md`, its work package or line items in `Implementation plan.md`, and say so in the commit.

## Where to change what

- A demo step, its text, its command, its `done` check: `app/content.py` (tabs 1-4) or `app/content_more.py` (tabs 5-7). Recipe: `app/CLAUDE.md`
- Which steps are blocked and why (`REQS`, `NEEDS`, `STEP_RULES`): `app/content.py`
- Versions, names, namespaces, ports, PostgreSQL images: `config.env` (the single source). `app/content.py` reads versions from it. Check the exceptions below before changing a version or image
- What the Live panel and the pills know (clusters, pods, backups, `ops`, `_names`, `done`, `blocked`): `build_state()` in `app/server.py`
- What the Live graph draws: `app/static/live.js`. Colors and layout of the page: `app/static/app.css`, `app/static/base.css`
- Tabs, step cards, the intro page, SQL and Bash consoles in the browser: `app/static/app.js`; shared helpers (`$`, `h`, `api`, `ansi`): `app/static/util.js`
- An HTTP route: `class H` in `app/server.py` (`do_GET`, `do_POST`)
- kind topology (nodes, labels, taint, NodePort mapping): `kind-config.yaml`
- What provisioning installs: `00-provision.sh`, `manifests/`. Shared helpers for the root scripts: `lib.sh`
- The Reset button: `app/reset.sh`
- Start and stop of the UI: `app/start.sh`, `app/stop.sh`

## Commands

```bash
./00-provision.sh                  # kind, images, cert-manager, RustFS, Klio key, web UI on :8090
./99-deprovision.sh                # remove everything (keeps keys/)
app/start.sh | app/stop.sh         # restart only the UI after editing app/server.py or app/content*.py
python3 app/check.py               # step wiring is consistent (no cluster needed)
node app/tests/render_check.js     # the Live graph draws the built and recorded states (no cluster, no browser)
python3 -m py_compile app/server.py app/content.py app/content_more.py app/check.py
for f in 00-provision.sh 99-deprovision.sh lib.sh app/*.sh; do bash -n "$f"; done
node --check app/static/app.js && node --check app/static/live.js && node --check app/static/util.js
export KUBECONFIG="$PWD/state/kubeconfig"   # use the demo's kubectl in a terminal
```

Static files are served from disk on every request: a change in `app/static/` needs a browser reload, not a restart. `app/content*.py` and `app/server.py` need `app/start.sh`. The UI log is `state/ui.log`.

## What the code does not show

- The command in a step card is exactly what runs: `/api/run` executes it with `bash -c`, working directory the repo root, the demo's private kubeconfig (default namespace `demo`). What the user sees is what executes, so never hide a flag or a second command in the server.
- Nothing about progress is stored. A step's `done` is a function of the live state, evaluated on each poll. Steps without `done` show "ran" for the current page session only.
- Steps are identified by strings like `"2.5"`. That id appears in `NEEDS`, in `REQS` (the step a missing requirement links to), in prose ("step 2.8") and in README.md. Renumbering or inserting a step means updating all four; `app/check.py` catches the first three except README.md.
- `content.py` reads `config.env` with a regex that only matches lines of the form `NAME="${NAME:-value}"`. A line in another form (for example `NS_DEMO="demo"`) is invisible to Python, and `server.py` hardcodes `NS_DEMO, NS_KLIO` and the ports' defaults itself. Change those in both places.
- PostgreSQL versions: `config.env` owns `PG_FROM_MAJOR`, `PG_FROM_TAG`, `PG_MINOR_TAG`, `PG_TO_MAJOR` and `PG_TO_TAG`; step text writes them as `@PG_..@` tokens that `all_tabs()` fills, and `PG_IMAGES` is built from them. `app/check.py` fails when another source file types one of the tags. The Klio tab follows `PG_TO_MAJOR`: test Klio on a new major before changing it. Majors typed as `major: 16` in manifests are tokens too; a new manifest must use the token.
- `app/reset.sh` has its own list of what a demo creates. A new step that creates a new kind of object must be added there, or Reset leaves it behind and the "back to right after provisioning" promise breaks. Reset keeps kind, images, cert-manager, RustFS, the Age key and the UI.
- The server runs arbitrary shell for whoever can reach it. It binds `127.0.0.1`, `_ok_host` rejects other Host or Origin headers (DNS rebinding, cross-site), and every POST needs the header `X-Demo: 1`. Do not loosen any of the three, and do not bind another address.
- Cheap frequent reads go through `kubectl proxy` (class `Proxy`) and a background poller thread every ~1.5 s; the browser polls `/api/state` every 1.2 s. A slow `build_state()` makes the whole UI feel slow.
- `kubectl cnpg psql` inside a step prints a TTY warning; `server.py` strips it (`NOISE`). Do not "fix" the warning in the commands.
- `00-provision.sh` deliberately does not install the CloudNativePG operator, the Barman Cloud plugin or Klio: installing them is steps 1.3, 1.5 and 7.1. Keep it that way.
- Backups from a replica wait for `archive_timeout`, so steps use `target: primary`. A base backup is only restorable once the WAL that ends it is archived, which is why steps 3.2 and 4.1 switch the WAL segment and wait.
- Klio is experimental and pinned (`KLIO_VERSION`). Its RustFS sample is fetched from the Klio repo at that same tag in `00-provision.sh`.
- The user's shell is zsh: a command kept in a variable is not word-split (write a function), and `$VAR:path` is a modifier (write `${VAR}:path`).
- Never read `state/kubeconfig` or `keys/` (credentials). `state/` and `keys/` are git-ignored; keep them so.
