# Plan: Reset in the top bar, only when there is something to reset, and consoles that minimize (ideas 9 and 10)

**Maturity: Medium (built unattended with `/get-lucky` on 2026-12-02, at maturity Low, on Stephen's explicit request).** Evidence: `COMMENTS.md` #2, #5, #6. Work package: `Implementation plan.md`, WP7. Assessment: inline (a small UI change with decisions already given as defaults in the plan); no three-agent review.

## Decisions (answered by the run, 2026-12-02)

| Question | Decision | Confidence | Why |
| :-- | :-- | :-- | :-- |
| Where is Reset? | In the top bar, right after the product name, a coral outline button; removed from the Intro tab, which now points to it | high | Stephen asked for the top left (#5) |
| When is it on? | `resetState(state)` (pure, in `util.js`): on when a cluster, backup, pooler, Klio server, ObjectStore, the writer, the operator, the Barman plugin or Klio exists, or the server's `leftovers` flag is set (Klio secrets or servers); off with the reason "Nothing to reset yet" | med | The state does not see bucket contents: a demo that only left bucket data shows as off (documented in the function) |
| How does it ask? | An in-page dialog, not `confirm()`: the Cancel button has the focus, so Enter cancels; the red button says "Remove everything"; Escape and the backdrop cancel | high | One Enter must not wipe the demo (#5) |
| Console | Minimize button for the Bash and SQL consoles: the modal shrinks to a bar at the bottom right, the body is hidden but kept, so the shell and its running commands survive; Restore brings it back and fires a resize | med | Smallest change that keeps the shell session (#2). A docked drawer rejected: larger, and not asked for first |

## Alternatives rejected

- A docked bottom drawer for the consoles: needs the page layout to reserve space and a drag handle.
- Hiding the Reset button on a fresh platform: a disabled button with a reason teaches that it exists.
- A piecewise Delete menu like the modern demo: a different feature (noted in `Ideas for improvement.md`, idea 9).

## Line items (all built, one commit)

1. `index.html`, `app.css`, `app.js`: the button in the top bar, `markReset()`, `confirmReset()`, the Intro text.
2. `util.js`: `resetState()`; `server.py`: `leftovers`.
3. `app.js`, `app.css`: `minimizable()` on the modal, used by the Bash and SQL consoles.

## Verification

- `node app/tests/render_check.js`: 14 scenarios, `resetState()` has five cases (fresh off, operator on, ObjectStore on, leftovers on, unreachable off with a reason).
- Live: after restart `/api/state` carries `leftovers` (false here) and the page source has `#reset-btn`.
- NOT run: the page in a browser. The dialog, the focus on Cancel, the disabled look, the minimized bar, and the shell surviving a minimize were not exercised, because no browser was used; they are written from the code only.
