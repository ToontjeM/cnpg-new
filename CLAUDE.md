# CloudNativePG Studio

A GUI-driven CloudNativePG demo on a local kind cluster. Every step shows the exact command, the user can edit it, and the server runs it. A Live cluster panel shows what Kubernetes does about each command. Running it: README.md. Authoring steps: `app/CLAUDE.md` (loads when you work under `app/`).

Stephen's open comments with findings: `COMMENTS.md` (read Parts 1 to 5 before starting a change; when a comment is resolved, delete its detail section in the appendix and its rows in the Part 2 and Part 3 tables, and say so in the commit).

The original script-driven demo is gone from `~/Code/` (there is no `../cnpg`); README.md keeps its script-to-tab mapping as history. Do not point a new reference at `../cnpg`.

## Rules

Every change keeps all six true. A change is done when its "Done when" cell holds.

| # | Rule | Done when | Skill |
| :-- | :-- | :-- | :-- |
| 1 | One script provisions everything the demo needs: `00-provision.sh` | on a machine with the prerequisites it ends with the UI answering on :8090, with no manual step, and it is safe to re-run | `diagnosing-bugs` when it fails |
| 2 | One script removes it: `99-deprovision.sh` | afterwards `kind get clusters` no longer lists `cnpg-demo`, `state/` is empty and nothing listens on :8090. `keys/` (Age key pair) and the Docker image cache are kept on purpose and the script says so | |
| 3 | Dependencies stay minimal | the server imports the Python standard library only, the page has no framework, bundler, build step or CDN script (xterm is vendored in `app/static/vendor/`), the host needs only what README.md lists. A new dependency comes with a written reason and Stephen's yes | `research` (cite sources) |
| 4 | Code is easy to read and change | a name, version or port lives in one place (Where to change what), a change touches the module that owns it, no copy of a value that another file already holds | `simplify` after each change, `codebase-design` for module boundaries |
| 5 | The checks run and pass | `python3 app/check.py` and the syntax checks under Commands are green before every commit. A change to the step graph (ids, `NEEDS`, `REQS`) is proven by `check.py`; a change to a step's command is proven by running that step in the UI and saying so | `diagnosing-bugs` for a red check, `security-review` for anything that touches `_ok_host`, `/api/run`, the consoles or puts cluster data into markup |
| 6 | Docs follow the change | README.md (tabs, files, ports, versions, troubleshooting) and the CLAUDE.md files state what is now true, in the same commit | `writing-for-agents` for CLAUDE.md files, `code-review` before a commit that touches `app/server.py` |

There is no unit-test suite yet. Do not write "tests pass" for a change that only ran `check.py`: say what ran and what did not (for example "step 5.3 not run against a live cluster").

## How a change reaches main

`origin` is `github.com/ToontjeM/cnpg-new`; the history is direct commits on `main`. Keep that, one commit per change, with a message that says what changed and why. Do not push, force-push or open a PR unless Stephen asks. Docs-only commits are fine on `main`.

## Where ideas for improvement are written

Ideas, comments and findings (`COMMENTS.md`) are written only on the branch that is checked out when they come up (check with `git branch --show-current`). Do not switch to `main` to add them, do not copy or merge them to `main` unless Stephen asks, and say which branch they were committed on. `COMMENTS.md` is already on `main` (commit `bede330`); from there on, new and changed ideas live on the active branch only.

## Ideas, plans and their maturity

Every idea in `Ideas for improvement.md` has a plan in `plans/<Idea_name>/README.md` (one folder per idea; research notes go in the same folder as `research.md`). The folder is created when work on the plan starts, so an idea without a folder is "Not started". `Implementation plan.md` is the combined build order of all ideas; the plan folders are where each idea is worked out.

**Maturity.** Each idea carries one level, in the "Plan maturity" column of the table in `Ideas for improvement.md` and on the first line of its plan (`**Maturity: Low.**`). Raise it only when the definition is met, never to unblock work.

| Level | Meaning |
| :-- | :-- |
| Not started | A comment or a one-line idea. No findings, no plan folder |
| Low | Findings and options are written, decisions are open with Stephen, or the plan folder holds only a stub. A draft work package in `Implementation plan.md` does not raise it |
| Medium | The plan folder exists. The decisions are settled with Stephen (through the grilling or the research) and recorded with a date. Line items and verification are drafted, some points still open and listed |
| High | Every line item has a binary "done when", the verification is written first, risks are listed, no decision is open, and Stephen has read the plan |

**What to do at each level.**

1. **Not started or Low:** run the `grilling` skill with Stephen on that idea, one idea at a time, until its open decisions are answered. Use the `research` skill first when a question can be answered from sources (cite them). Write the answers into the plan folder with the date. Do not implement.
2. **Medium:** close the open points, one question at a time, until the plan is High.
3. **High:** the idea may be implemented, following the plan's line items, one commit per line item.
4. **Implementing below High** only when Stephen asks for it explicitly (his words, in the conversation). Say in the plan and in the commit message that it was built at maturity X on his request, and which decisions were still open.

**When research or grilling ends, or Stephen asks to implement below High,** update the files in this order, in the same commit:

1. The plan folder: decisions settled (with date), line items, verification, open points.
2. `Implementation plan.md`: the work package of that idea. Replace the "defaults taken" it assumed by what was settled, and fix its line items and "done when".
3. `Ideas for improvement.md`: the idea's maturity, and any fact the plan proved wrong.

**After each plan, evaluate the other ideas against it** before moving on:

- **Merge** two ideas when their plans touch the same files and the same data and would be built and reviewed together. Keep the numbers stable: the merged row says "merged into N" and the work package table in `Implementation plan.md` is updated. Do not renumber.
- **Split** an idea when its plan is too large to review as one change.
- **Refine** the text, sizes and dependencies of the other ideas and work packages when the new plan changes a fact they rely on (a new field in the state, a new file, a decision that settles a shared question).
- Say in the commit message what was merged, split or refined, or that nothing needed to change.

When an idea is built, delete its plan folder, its section in `Ideas for improvement.md`, its work package or line items in `Implementation plan.md`, and its comments in `COMMENTS.md`, and say so in the commit.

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
