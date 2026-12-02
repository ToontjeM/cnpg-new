# Plan: Make the page follow the cluster (idea 1)

**Maturity: Medium (built unattended with `/get-lucky` on 2026-12-02, at maturity Low, on Stephen's explicit request).** The root cause was never observed; this build makes staleness visible and removes the known ways a page can keep an old picture. Decisions below were open when the run started and were answered by the run itself, with a confidence. Review the ones marked low first.

Idea: `Ideas for improvement.md`, section 1. Work package: `Implementation plan.md`, WP1. Evidence: `COMMENTS.md` Part 2.

## Decisions (answered by the run, 2026-12-02)

| Q | Question | Decision | Confidence | Why |
| :-- | :-- | :-- | :-- | :-- |
| Q1 | Evidence first or fix first | Fix all items in one pass, with the logging and the age dot in it | high | The logging and the dot are the evidence if it freezes again |
| Q2 | When is the header dot "old" | Amber after 3 s, red after 10 s; the tooltip gives the age | med | Poll is 1.2 s and the server rebuild 1.5 s, so 3 s is two missed rounds |
| Q3 | Poll cadence | 0.6 s while a step runs, 1.2 s idle, one poll at a time (`setTimeout` chain, not `setInterval`) | high | `/api/state` answered in about 2 ms on 2026-12-02 (measured earlier this session); not re-measured after this change, because no cluster existed |
| Q4 | Fresh snapshot at the end of a step | Show the old state at once, then swap in `/api/state?fresh=1` | high | Matches the old behaviour, adds one round trip |
| Q5 | Hiding server errors | Retry once on 5xx after 0.3 s; 403 and 404 stay "empty list" (as before); every poll failure is logged once per change | med | A missing CRD group is a 404 already; 5xx happens while CRDs are re-created |
| Q6 | Finished join job on the graph | Dropped as soon as the cluster has all its instances ready; kept (up to 2 min) while it is not | med | "its instance is ready" is not in the state, the cluster-wide count is |
| Q7 | Node render check | Yes, `app/tests/render_check.js`, developer only | high | Added in WP0 |
| Q9 | Browser console check | Not needed to build; the dot and `ui.log` now produce the evidence | med | |

## Alternatives rejected

- WebSocket or Server-Sent Events push: a new moving part, and the poller already answers in 10 ms. Rejected.
- Only a "Refresh" button: hides the bug instead of showing it. Kept as an extra, not as the fix.

## Line items (all built, one commit)

1. `server.py`: `log()`; poll failures logged once per change; `build_state()` over 2 s logged; `publish()` replaces the snapshot without an empty moment.
2. `util.js`, `app.js`: `ordered()` tickets; an older answer is dropped; GET requests time out after 8 s so one hung request cannot stop the poll chain.
3. `server.py`, `app.js`: `/api/state?fresh=1`; the run handler asks for it when a step ends.
4. `live.js`, `app.css`: the dot is amber after 3 s and red after 10 s, with the age in the tooltip.
5. `app.js`, `live.js`: refresh on `focus` and `visibilitychange`; a "Refresh" button in the Live header.
6. `app.js`: a click on a blocked Run shows the reason as a toast.
7. `server.py`: `Proxy.get()` retries once on 5xx.
8. `live.js`: a finished join job disappears once all instances are ready.
9. `app.js`: poll every 0.6 s while a step runs.

## Verification

- `node app/tests/render_check.js`: the dot (fresh, 5 s, 20 s), the ordering helper, the join job (kept while the instance is not ready, dropped after).
- Not run: the four live scenarios of the plan with a stopwatch (scale-out, pooler, tab 7, Reset then 1.4) and the browser itself. See the commit message for what was run against the cluster.
