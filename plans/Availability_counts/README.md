# Plan: Availability counts on the app-writer pill (idea 8, with phase 3 of idea 13)

**Maturity: Medium (built unattended with `/get-lucky` on 2026-12-02, at maturity Low, on Stephen's explicit request).** Evidence: `COMMENTS.md` #22, #11. Work package: `Implementation plan.md`, WP5. Assessment: three-agent process (two Sonnet reviewers in parallel, then a Sonnet arbiter).

## Reviews and decision

- **Agent 1 (usability):** "longest gap" hides the failover versus switchover contrast; a 5 s counter line lags by up to 10 s; do not say "lost"; "failed" depends on the failure mode, label it "failed attempts" and note an insert that timed out may still have committed; label the counters as since the writer started; the pill has no room under it; writes per second adds little.
- **Agent 2 (code quality):** `tailLines=1` would usually return a write line, and step 5.2 greps `-v 'written on'`, so append the counters to every line; put the parser in a new pure module `app/writer.py` with cases in `check.py`; follow the probe pattern (poller fills a module dict, `build_state` only copies it); add `Proxy.get_text`; reject browser-side history, a database table, RBAC, `kubectl exec`, a separate 5 s line.
- **Agent 3 (arbiter): implement modified.** Main number is the last outage, no rate on the pill, states "writing" and "no writes for N s", never "lost", counters on every line, stale after 12 s, the longest outage in the tooltip only.

## Decisions as built (2026-12-02)

| Question | Decision | Confidence |
| :-- | :-- | :-- |
| Line format | `HH:MM:SS  <result>  ok=N failed=N down=S gap=S max=S`, one per attempt; `down` is the time since the last success, `gap` the last outage of 2 s or more, `max` the longest | high |
| State rule | `down` under 3 s is "writing", 3 s or more is "no writes for N s" (coral) | med (the 3 s is a choice) |
| Stale | A line unchanged for 12 s (server monotonic clock) gives no numbers and no state | high |
| Where the pill text goes | Two short lines inside the cluster frame at the left (the 16 px under the pill cannot hold them); "last outage" only after one happened; failed attempts in the tooltip and in the cluster footer | med (not looked at in a browser) |
| Rate on the pill | Dropped (arbiter) | high |
| Counter reset | Counters restart with the pod (step 2.8 restarts it); the tooltip says "since the writer pod started" | high |

## Line items (all built, one commit)

1. Step 2.5 (`app/content.py`): the writer prints the counters; new note. Steps 5.2 to 5.4 (`app/content_more.py`) print `kubectl logs deploy/app-writer --tail=1` afterwards.
2. `app/writer.py`: `parse_line`, `advance`, `view`. `app/check.py`: parser cases and a check that step 2.5's per-attempt line prints every key.
3. `app/server.py`: `Proxy.get_text`, `read_writer`, `writer_pod`, `WRITER`, `st["writer"]`.
4. `app/static/live.js`: `writerText()` and a footer note; `app/tests/render_check.js`: a scenario.
5. README and `app/CLAUDE.md`.

## Verification and what it showed

- `check.py` (with a negative test: renaming `max=` in the echo line makes it fail), `py_compile`, `node --check`, the render check (15 scenarios).
- Live, 2026-12-02 (PostgreSQL 17.5, three instances, the writer connecting to `pg-main-rw`): `/api/state` carried `writer` as soon as the writer ran, and cost about 1 ms per request. The poller polled the log every 2 s.
- **Measured, one run each, on a laptop:** step 5.3 (switchover) gave a gap of **10.0 s** (13 failed attempts); step 5.2 (failover) a gap of **6.9 s** (2 more failed attempts). This contradicts the expectation in `Ideas for improvement.md` that a switchover shows close to no outage. The step notes make no promise; the numbers are one sample and the cause (the writer's 3 s connect timeout and 5 s `timeout`, the `-rw` service switching, smart shutdown) was not investigated.
- NOT run: the page in a browser (the pill text placement is geometry from the code), the writer after step 2.8 (pooler), step 5.4.
