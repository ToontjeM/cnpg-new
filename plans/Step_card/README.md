# Plan: The step card: second title, colored commands (idea 6; stages 1 and 2 built, stage 3 deferred)

**Maturity: Medium (built unattended with `/get-lucky` on 2026-12-02, at maturity Low, on Stephen's explicit request).** Evidence: `COMMENTS.md` #4, #20, #30, #31. Index entry: `Implementation plan.md`, WP9. Assessment: inline (no three-agent review: the plan's gates for the editor could not be passed without Stephen).

## Decisions (answered by the run, 2026-12-02)

| Question | Decision | Confidence | Why |
| :-- | :-- | :-- | :-- |
| Second title | A required one-line `what` under every story title, written for all 55 steps; `check.py` fails when it is missing or has a newline | high (the mechanism), med (the 55 texts: written by me, from each step's first commands) | The story titles stay (Stephen likes them) |
| How are commands colored | `app/static/cmdcolor.js` (pure): ctl (changes the cluster or data, bold), chk (shows the consequence), plb (plumbing, grey), body (a heredoc: YAML keys and comments tinted), by the first words of each line | med | A heuristic, listed below |
| Overlay on the editable box, or a view? | **A colored read-only view that switches to the plain editable box on click or keyboard focus, and back on blur.** What runs is always the textarea's text | med | An overlay needs pixel alignment with scrolling, which was not testable without a browser |
| Legend | One line under each tab title: bold changes, blue shows the consequence, grey is plumbing | high | |
| YAML and SQL in their own editor with a clean shell box (stage 3) | **Deferred.** Not built | high that deferring is right | It adds a file write to `/api/run` (`state/manifests/<id>.yaml`), the plan requires `security-review` and Stephen's look first, and the look cannot be checked without a browser |

## How good is the classifier (measured on all 55 steps, 2026-12-02)

About 810 command lines: 70 control, 123 check, 152 plumbing, 461 heredoc body, 4 unclassified (user-defined shell functions such as `backup ...` and `drain ...` in tab 7, and a closing `)`). Assignments such as `POD=$(kubectl get ...)` take the class of the command inside; `kubectl -n ns verb` is read as `kubectl verb`; `kubectl cnpg psql` is a check unless the SQL has a write keyword; a backslash continuation keeps the class of its first line. The render check has cases for each rule. Not reviewed by Stephen: lines may be classed differently from his reading.

## Alternatives rejected

- A vendored editor library (CodeMirror): rule 3, a bundle to commit.
- Generating `what` from the command: the point is the human summary.
- Giving the heredoc YAML syntax-aware SQL and YAML coloring beyond keys and comments: more code, not asked for yet.

## Line items

Built, one commit: 1. `what` in all 55 steps (`app/content.py`, `app/content_more.py`) and the check in `app/check.py`; the card shows it (`app/static/app.js`, `app.css`). 2. `app/static/cmdcolor.js`, the view and edit toggle, the legend; render check scenario with the rules and the escaping.

Deferred: 3. The editor with its own window for YAML and SQL, files in `state/manifests/`, `reset.sh` clearing them, and the security cases (plan below, "Stage 3, still open").

## Verification

- `check.py` (every step has a one-line `what`), `node --check`, the render check (19 scenarios, one new with the classification rules, a hostile line escaped, YAML key tinting).
- The text sent to `/api/run` is still the textarea's value; the view only displays it. Reset restores the text and redraws the view.
- NOT run: the page in a browser. The click-to-edit toggle, the colors, the focus behaviour and the look of the `what` line are written from the code only.

Idea 15 (2026-12-03) is merged into this plan: Stephen asks again for stage 3, with the editor directly under the command box and `apply` calling the file. No decision changed; see idea 6 in `Branch ideas.md`, "Stephen asks again".

## Stage 3, still open: the editor (from the earlier work package, 2026-12-02)

**Objective.** YAML and SQL in their own editor with a clean shell box, the file written to `state/manifests/` and applied by the command. Stage 3 adds a file write to `/api/run`, so it has a review gate.

**Context.** 21 of 55 steps contain a heredoc: 18 YAML and 3 SQL; five substitute shell values (4.5, 7.8, 7.9, 7.10, 7.12) and stay as they are. The command shown must be exactly what runs. The modern demo's highlighters are 15 lines (YAML) and 30 lines (SQL, pure `sqlSegments`).

**Out of scope.** A vendored editor library; auto-format of YAML; the five substituting heredocs; changing what a command does.

**Verification, written first.**
- Security cases (fail first): `/api/run` with a step id like `../x` writes nothing outside `state/manifests/`; the file name comes only from the step id and index, never from the browser; a 1 MB body is refused.
- Equivalence: for each of the 16 file-based steps, the text the old card sent equals the new command plus the file content (a diff of the two scripts).

**Line items.**
1. Editor spike: one YAML step (2.8) with its own editor, the file written to `state/manifests/2.8-pooler.yaml`, the command `kubectl apply -f state/manifests/2.8-pooler.yaml`. Done when step 2.8 runs and an edit in the editor changes what is applied. **Gate: the developer and `security-review` before item 2.**
2. The other 12 plain YAML steps and the 3 SQL steps; `reset.sh` clears `state/manifests/`; `99-deprovision.sh` leaves it empty with the rest of `state/`. Done when the equivalence diff is empty and Reset leaves nothing behind.
3. README, `CLAUDE.md`, `app/CLAUDE.md`: the editor and the folder. Done.

**Overall success.** `check.py` green; the security cases pass; the diff of old and new scripts is empty; every changed step was run in the UI and the commit names the ones not run.

**Defaults taken for the open decisions.** Editor input is a file in `state/manifests/`, not stdin; the command-color view stays read-only until the developer has looked at it.
