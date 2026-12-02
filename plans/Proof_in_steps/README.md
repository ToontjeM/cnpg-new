# Plan: Proof in the steps: PITR verdict, progress in 6.2, one meaning for "done" (idea 4, and the progress part of idea 2)

**Maturity: Medium (built unattended with `/get-lucky` on 2026-12-02, at maturity Low, on Stephen's explicit request).** Evidence: `COMMENTS.md` #21, #25, #26. Work package: `Implementation plan.md`, WP8.

## Decisions (answered by the run, 2026-12-02)

| Question | Decision | Confidence | Why |
| :-- | :-- | :-- | :-- |
| How to prove 4.5 | Print `recovered_ok = true` from `count(*) = 2 and max(ts) <= '$TARGET'` on `pg-pitr`; keep `done` as `healthy("pg-pitr")` | high | No new probe in the poller (kept the poller cheap) |
| Stronger proof like the modern demo (1,000 reserved rows)? | No, two orders are enough for the story | med | More rows would need a bigger change to 4.3 and 4.4 |
| 6.2 progress | A loop that prints the time, the cluster phase and the jobs every 10 s, up to 15 minutes, and fails if the cluster is still not ready | high | The step was silent for as long as the upgrade lasts |
| One meaning for "done" | Filled dot and "done" for steps the cluster confirms; hollow ring and "ran" for steps only this page remembers; a legend line on every tab. Giving every step a `done` was rejected | high | `app/CLAUDE.md` forbids a `done` the cluster cannot hold |
| Do read-only steps count toward the tab tick? | No change: only steps with `done` count, as before; the legend says what "ran" means | med | |

## Line items (built, one commit)

1. `app/content.py` step 4.5: the verdict line and a new note.
2. `app/content_more.py` step 6.2: the progress loop and a new note.
3. `app/static/app.js`, `app.css`: the hollow ring for steps without `done` and the legend line on every tab.

## Verification

- Live, 2026-12-02: steps 1.1, 1.3, 1.5 to 1.7, 2.1, 2.4, 3.2, 4.3, 4.4, 4.5 run through `/api/run`; 4.5 ended rc 0 and its query printed `recovered_ok = true`. The same query with the target moved one hour earlier printed `recovered_ok = false`; `pg-pitr` held exactly `order 1` and `order 2`.
- Step 6.2 (after 6.1) ran live: rc 0 in 128 s; the loop printed the phase and the jobs every 10 s (`Upgrading Postgres major version` with `pg-main-2-major-upgrade`, then `Creating a new replica` with the join jobs); `after:  PostgreSQL 17.5` and `100000 rows in events, all still there`. The duration is in the step's note.
- `check.py`, `node --check` and the render check pass. The dot styling was NOT looked at in a browser.
