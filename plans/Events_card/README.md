# Plan: The Kubernetes events card (idea 13, phase 4)

**Maturity: Medium (built unattended with `/get-lucky` on 2026-12-02, at maturity Low, on Stephen's explicit request).** Evidence: `COMMENTS.md` Part 5 (the modern demo's events card). Work package: `Implementation plan.md`, WP6. Assessment: inline; the open question was the clock zero.

## Decisions (answered by the run, 2026-12-02)

| Question | Decision | Confidence | Why |
| :-- | :-- | :-- | :-- |
| Clock zero | The creation time of the `cnpg-controller-manager` Deployment (`kube_stats.started_at`); no zero (elapsed empty) while the operator does not exist | med | `CLAUDE.md` says no progress is stored; a Reset removes the operator, so the clock restarts at step 1.3. Events from before it read negative |
| Which events | The `demo` namespace only, newest 40, newest first | high | Same size as the modern demo; other namespaces are noise for a demo |
| Where the rows are made | `kube_stats.event_rows` (pure, tested in `check.py`); `build_state()` makes one more proxy read | high | The poller is the only caller except `?fresh=1` |
| Safety | Every text goes through `esc()`; messages are cut at 300 characters by the server | high | Event messages come from the cluster |
| Where it is drawn | A "Kubernetes events" section under the legend in the Live panel, 280 px high, scrolls | med | Not seen in a browser |

## Alternatives rejected

- Storing a "demo started" time in a state file like the modern demo: breaks the no-stored-progress rule.
- Filtering or searching events: not asked for.

## Line items (all built, one commit)

1. `app/kube_stats.py`: `event_rows`, `started_at`; cases in `app/check.py`.
2. `app/server.py`: `events` in the state. `app/static/live.js`, `app.css`: the card; `app/tests/render_check.js`: a scenario (order, `+MM:SS`, `+1:02:05`, `-00:02`, a hostile message, the count, the empty state).
3. `app/CLAUDE.md`.

## Verification

- `check.py`, `node --check`, the render check (18 scenarios).
- Live, 2026-12-02: `/api/state` carried 40 events, newest first, `elapsed` 1155 s down to 616 s after the operator install; `/api/state` about 1 ms, `?fresh=1` about 40 ms.
- Security: read by hand, every cluster-supplied text goes through `esc()` (which escapes `& < > "`; the one attribute is double-quoted). The `security-review` skill was NOT run.
- NOT run: the page in a browser; a Reset followed by a new run to see the clock restart.
