# CloudNativePG Studio

A GUI-driven CloudNativePG demo on a local kind cluster: each step shows the exact command, the user can edit it, the server runs it, and a Live cluster panel shows what Kubernetes does about it. Run it: README.md. Write steps: `app/CLAUDE.md` (loads under `app/`). The original script-driven demo is gone; README.md keeps its script-to-tab mapping as history, and no reference points outside this repo.

## Workflow

- **One branch, one objective.** Before the first commit, the first lines of the branch's `Branch ideas.md` state *Objective* (one sentence), *Impact on the demo* (what someone running it sees or can do differently) and *Idea(s)* (numbers from `Ideas for improvement.md`; one idea per branch, more only when they cannot be built or reviewed apart, with the reason). A different objective gets a new branch, named after its idea (`idea-8-availability-counts`).
- **Squash and merge.** A branch reaches `main` by pull request, squashed to one commit whose message is the branch's `version.md` entry plus `Idea: N`; branch commits stay small (one per line item). Push, force-push or open a pull request only when the developer asks. The one direct commit to `main` is `Ideas for improvement.md`. After the merge, delete the branch (remote with the pull request, local with `git branch -D`, then `git fetch --prune`) and start the next idea from a fresh branch off `main`; tag the tip of an experiment branch first (`experiment/<name>-<date>`), because its commit history is the evidence.
- **version.md at every commit.** `version.md` is the history for someone who has not followed the work, newest first, the branch in progress on top. Each commit reviews that entry and updates it in the same commit, or says "version.md: no change" in its message. An entry has *Goal*; *Impact on the demo*; *Big changes* (3 to 7 bullets: what changed and why it matters, with the idea number; mechanics stay in the commit); *Not done or not verified*. Goal and impact come first, hashes stay out (the squash changes them), numbers appear only when measured, a typo or an invisible refactor gets no bullet. Before the squash, the heading "In progress: `branch name`" becomes the date and a title; two branches editing the top entry keep both, newer on top.
- **Ideas.** Any comment, suggestion or idea, and planning, grading or building one: read `docs/workflow.md` first. An idea's plan lives only in `plans/<Idea_name>/README.md`; `Implementation plan.md` is an index (order, dependencies, one row per package linking to its plan folder) and never holds plan text.

## Rules

Every change keeps all six true; it is done when its "Done when" cell holds.

| # | Rule | Done when | Skill |
| :-- | :-- | :-- | :-- |
| 1 | One script provisions everything: `00-provision.sh` | on a machine with the prerequisites it ends with the UI answering on :8090, with no manual step, and is safe to re-run | `diagnosing-bugs` when it fails |
| 2 | One script removes it: `99-deprovision.sh` | `kind get clusters` no longer lists `cnpg-demo`, `state/` is empty, nothing listens on :8090; `keys/` (Age key pair) and the Docker image cache stay on purpose and the script says so | |
| 3 | Minimal dependencies | the server imports the Python standard library only; the page has no framework, bundler, build step or CDN script (xterm is vendored in `app/static/vendor/`); the host needs only what README.md lists; a new dependency comes with a written reason and the developer's yes | `research` (cite sources) |
| 4 | Easy to read and change | a name, version or port lives in one place; a change touches the module that owns it (Where to change what); no copy of a value another file holds | `simplify` after each change, `codebase-design` for module boundaries |
| 5 | Checks green | the checks under Commands pass before every commit; a behaviour change comes with a check that fails without it, where one can be written; the report says what ran and what did not ("step 5.3 not run against a live cluster"), and never "tests pass" for `check.py` alone. A change to a step's command is proven by running that step in the UI | `tdd`, `diagnosing-bugs` for a red check, `security-review` for anything that touches `_ok_host`, `/api/run`, the consoles or puts cluster data into markup |
| 6 | Docs follow the change | README.md (running the demo), `version.md` and the CLAUDE.md files state what is now true, in the same commit | `writing-for-agents` for CLAUDE.md files, `code-review` before the commit |

## Where to change what

- A demo step (text, command, `done` check): `app/content.py` (tabs 1-4) or `app/content_more.py` (tabs 5-7); recipe in `app/CLAUDE.md`. Which steps are blocked and why (`REQS`, `NEEDS`, `STEP_RULES`): `app/content.py`
- Versions, names, namespaces, ports, PostgreSQL images: `config.env`, the single source (`app/content.py` reads versions from it; see the gotchas before changing one)
- What the Live panel and the pills know (clusters, pods, backups, `ops`, `_names`, `done`, `blocked`): `build_state()` in `app/server.py`. An HTTP route: `class H` there (`do_GET`, `do_POST`)
- What the Live graph draws: `app/static/live.js`. Colors and layout: `app/static/app.css`, `app/static/base.css`
- Tabs, step cards, intro page, SQL and Bash consoles: `app/static/app.js`; shared helpers (`$`, `h`, `api`, `ansi`): `app/static/util.js`
- kind topology (nodes, labels, taint, NodePort mapping): `kind-config.yaml`. What provisioning installs: `00-provision.sh`, `manifests/`; helpers for the root scripts: `lib.sh`
- The Reset button: `app/reset.sh`. Start and stop of the UI: `app/start.sh`, `app/stop.sh`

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

`app/static/` is served from disk: reload the browser. `app/content*.py` and `app/server.py` need `app/start.sh`. The UI log is `state/ui.log`.

## Gotchas the code does not show

- **What the user sees is what runs.** `/api/run` executes the step card's command with `bash -c`, working directory the repo root, the demo's private kubeconfig, default namespace `demo`. Every flag and command stays visible in the card.
- **Progress is not stored.** A step's `done` is a function of the live state, evaluated on each poll; a step without `done` shows "ran" for the current page session only.
- **Step ids are strings** like `"2.5"` and appear in `NEEDS`, `REQS` (the step a missing requirement links to), prose ("step 2.8") and README.md. Renumbering or inserting a step updates all four; `app/check.py` catches the first three.
- **`config.env` has two readers.** `content.py` reads only lines of the form `NAME="${NAME:-value}"`; a line like `NS_DEMO="demo"` is invisible to Python, and `server.py` hardcodes `NS_DEMO`, `NS_KLIO` and the ports' defaults. Change those in both places.
- **PostgreSQL versions** come from `config.env` (`PG_FROM_MAJOR`, `PG_FROM_TAG`, `PG_MINOR_TAG`, `PG_TO_MAJOR`, `PG_TO_TAG`). Step text writes them as `@PG_..@` tokens that `all_tabs()` fills, `PG_IMAGES` is built from them, and a manifest writes a major as the token, not `major: 16`; `app/check.py` fails on a typed tag. The Klio tab follows `PG_TO_MAJOR`: test Klio on a new major before changing it.
- **Reset has its own list.** `app/reset.sh` removes what the demo creates; a step that creates a new kind of object adds it there, or Reset leaves it behind. Reset keeps kind, images, cert-manager, RustFS, the Age key and the UI.
- **The server runs arbitrary shell for whoever reaches it.** Three guards stay as they are: it binds `127.0.0.1`, `_ok_host` rejects other Host or Origin headers (DNS rebinding, cross-site), every POST needs the header `X-Demo: 1`.
- **Speed.** Cheap frequent reads go through `kubectl proxy` (class `Proxy`) and a background poller (~1.5 s); the browser polls `/api/state` every 1.2 s. A slow `build_state()` slows the whole UI.
- **`kubectl cnpg psql`** prints a TTY warning that `server.py` strips (`NOISE`); the commands stay as they are.
- **Provisioning leaves the operators out on purpose:** `00-provision.sh` does not install CloudNativePG, the Barman Cloud plugin or Klio; steps 1.3, 1.5 and 7.1 do.
- **Backups** from a replica wait for `archive_timeout`, so steps use `target: primary`. A base backup is restorable once the WAL that ends it is archived, which is why steps 3.2 and 4.1 switch the WAL segment and wait.
- **Klio** is experimental and pinned (`KLIO_VERSION`); `00-provision.sh` fetches its RustFS sample from the Klio repo at that tag.
- **Shell:** commands run in the user's zsh: keep a command in a function, not a variable (no word-splitting), and write `${VAR}:path` (`$VAR:path` is a modifier).
- **Credentials** are in `state/kubeconfig` and `keys/`: leave them unread. Both stay git-ignored.
