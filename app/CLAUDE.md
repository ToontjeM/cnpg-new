# Authoring steps and content (app/)

Loaded when you work under `app/`. The root `CLAUDE.md` holds the rules; this file is the recipe.

## Shape of the content

`content.tabs()` and `content_more.tabs()` return a list of tabs. `all_tabs()` joins them, `render()` strips the Python callables and sends the result to `/api/content`.

- Tab: `id`, `nav`, `icon` (a name in `app/static/icons/`, with a `_w` white twin), `eyebrow`, `title`, `lede`, `concepts` (list of `{h, p}`), `docs` (list of `(name, url)`), `steps`. Text fields are HTML.
- Step: `id` (`"<tab>.<n>"`), `title`, `what` (one line under the title: the object or command the step really touches, for example `kubectl scale cluster --replicas=4`; `check.py` requires it), `why` (HTML, what and why), `cmd` (bash, shown in an editable box and run as is), optional `note` (HTML), `danger` (true makes the card red; use it for steps that delete or break things on purpose), `done` (a function `state -> bool`).
- `done` and requirement functions receive the dict `build_state()` makes in `app/server.py`. The keys you will use: `clusters` (each with `name`, `phase`, `ready`, `instances`, `ver`, `image`, `rows`, `fenced`, `hibernated`, `primary`), `pods`, `nodes`, `backups`, `ops` (booleans: `cnpg`, `barman`, `klio`, `certmanager`), and `_names` (sets of existing object names by kind, read through `has(kind, name)`). Use the helpers `cl`, `healthy`, `has`, `backup_done`, `major`, `rows_at_least`. A `done` that raises counts as false.

## Add a step

1. Pick the id. Appending to the end of a tab touches nothing else. Inserting in the middle renumbers: see "Renumbering".
2. Write the dict in the right `tabs()` list. The command must work from the repo root with the demo kubeconfig, so no `-n demo` needed, and it must run under `bash -c` without a TTY on stdin (`kubectl exec -it` and `kubectl cnpg psql` are fine, the server strips their warning).
3. If the command waits for something, make it wait explicitly (`kubectl wait`, `rollout status`, `until ...`); the step is finished when the command exits.
4. Add `done` when the cluster can say the step happened. Without it the card shows "ran" for the page session. Do not add `done` that reads anything the cluster does not hold.
5. If the step needs something to exist first, add its id to `NEEDS` in `app/content.py` with requirement keys from `REQS`. A new requirement is one `REQS` entry: `(predicate, message, step_to_link)`; the message may be a function of the state that returns `(message, step)`.
6. If the step creates a new kind of object, make `app/reset.sh` delete it.
7. If it uses an image, version or port, take it from `config.env` through the constants at the top of `content.py` (`CNPG`, `BARMAN`, `KLIO`, `PGIMG`). Add a new constant there, and a line in `config.env` of the form `NAME="${NAME:-value}"`, rather than typing the value.
8. Run `python3 app/check.py`, restart with `app/start.sh`, run the step in the UI against a live cluster, then run the step after it. Say in the commit what you ran.
9. Update README.md if the tab list or the demo flow changes.

## Renumbering

Update together: the step ids, `NEEDS` keys, `STEP_RULES` keys, the third element of every `REQS` entry that points at the step, every "step N.N" in `why` and `note`, README.md (it cites steps 1.2, 2.3, 2.9, 3.2 and 4.1 in prose), and the root `CLAUDE.md` (it cites 1.3, 1.5, 1.6, 3.2, 4.1, 6.1 and 7.1, plus the examples 2.8 and 5.3). Then `python3 app/check.py`.

## Writing the text

- `why` says what the step does and why it matters in one to three sentences, in plain words. `note` says what to look at in the Live panel or what comes next.
- Write for a demo audience that sees the command and the Live graph at the same time. Do not explain the command line by line.
- No em dashes. Use commas, parentheses or colons.
- Concepts and docs links point at `https://cloudnative-pg.io/documentation/current` (constant `DOCS`). Link to the page, not the project root.

## Front end

Plain JS, no build step, no framework, no CDN. Markup is built with `h(tag, attrs, ...kids)` from `util.js`; text that comes from the cluster goes through `textContent` or `esc()`, never into `html:` unescaped. `html:` is for text authored in `content*.py`. The `Live` module in `live.js` keeps pods as keyed SVG groups so CSS animations do not restart on redraw; keep that when you change what it draws. Colors in `live.js` are the Blue Coal palette constants at the top of the file.

## The writer's counters (app/writer.py)

Step 2.5's writer ends every log line with `ok= failed= down= gap= max=`. `app/writer.py` (pure) parses it; the poller reads the last log line of the newest ready `app-writer` pod every 2 s into `WRITER`, and `build_state()` sends `writer` (or `null` when the line is missing, unparsable or has not changed for 12 s). `live.js` only draws it. Change the line in step 2.5 and `writer.py` together: `check.py` fails when the step stops printing a key the parser reads. Known limit: a blocked `psql` delays the numbers by up to 5 s, and step 2.8 restarts the writer, which resets them.

## Measurements (app/kube_stats.py)

`kube_stats.py` (pure) turns numbers from the cluster into figures: `parse_quantity` and `disk_percent` for the disk badge, `parse_summary` and `advance_cpu` for CPU. The server thread `cpu_sampler` reads `/api/v1/nodes/<node>/proxy/stats/summary` every 5 s (the kubelet refreshes its figures every 10 to 15 s) into `CPU_M`; `build_state()` only reads it, so it never waits. A pod's `cpu` is `null` until two samples exist, after a restart or when the node cannot be read. `disk` on a cluster is the `app` database size over the primary's volume request, so WAL and other databases are not counted. `machine` (laptop load, Docker VM from `docker info`, node CPU and memory) feeds two chips in the Platform strip. `events` is `kube_stats.event_rows` of the `demo` namespace's events (newest 40, `elapsed` seconds since the operator Deployment was created: the demo's clock is derived from the cluster, nothing is stored); the page draws them in the Events card and every text goes through `esc()`. All of it is simply missing, never an error, when it cannot be read.

## Server (app/server.py)

One file: Kubernetes access (`Proxy`, `sh`), state building and probes (`build_state`, `poller`), command runner (`Job`), SQL console (`run_psql`), Bash console (`Term`, a pty), HTTP (`class H`). Keep the three security checks in `H` (see root CLAUDE.md). A new route goes in `do_GET` or `do_POST`; a route that runs anything goes in `do_POST`, behind `X-Demo`.
