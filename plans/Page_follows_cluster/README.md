# Plan: Make the page follow the cluster (idea 1)

**Maturity: Low.** Grilling started 2026-12-02, round 1 asked, not answered yet. Session paused; restart by asking Stephen the open questions below (or run the `grilling` skill again on idea 1).

Idea: `Ideas for improvement.md`, section 1. Work package: `Implementation plan.md`, WP1 (needs WP0 first). Evidence: `COMMENTS.md` Part 2.

## Round 1: questions waiting for Stephen (recommended answer in brackets)

| Q | Question | Recommended answer |
| :-- | :-- | :-- |
| Q1 | Evidence first or fix first? | Fix: build all nine line items in one pass, with the logging and the age dot in it |
| Q2 | Threshold for "old" on the Live header dot | Amber after 4 s, red after 10 s |
| Q3 | Poll cadence | 0.6 s while a step runs, 1.2 s idle, only if `/api/state` stays under 10 ms |
| Q4 | Fresh snapshot at the end of a step | Show the old state at once, swap in the fresh one when it arrives |
| Q5 | Hiding server errors (retry on 5xx, empty list for a missing CRD group) | Retry once, treat only "CRD group not found" as empty, log every case, pill "state may be incomplete" |
| Q6 | Finished join job on the graph | Keep it 10 s after it succeeds, then remove it |
| Q7 | Node-based render check as a developer tool | Yes, developer-only, listed in the README |
| Q8 | May I run `./00-provision.sh` when we start building | Yes, at build time, not during the grilling |
| Q9 | Browser inspection of the stuck page | Stephen runs the console line and sends the output |
| Q10 | When is it done | The four live scenarios (scale-out, pooler, tab 7, Reset then 1.4) within 3 s, plus one full pass of tabs 1 to 5 with no stale moment; leftovers become new comments |

## Settled decisions

None yet.

## Line items, verification, risks

Not drafted. The draft lives in `Implementation plan.md`, WP1, and does not raise the maturity.
