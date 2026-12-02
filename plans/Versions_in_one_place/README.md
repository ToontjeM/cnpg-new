# Plan: PostgreSQL versions in one place (idea 5; part 1 of work package WP11)

**Maturity: Medium (built unattended with `/get-lucky` on 2026-12-02, at maturity Low, on Stephen's explicit request).** Evidence: `COMMENTS.md` #8, #23. Part 2 (start on 17, upgrade to 18, `uuidv7()`) is idea 11 and is NOT built: see "Deferred".

## Decisions (answered by the run, 2026-12-02)

| Question | Decision | Confidence | Why |
| :-- | :-- | :-- | :-- |
| How do step texts get the versions? | `@PG_..@` tokens in the text, filled once in `content.all_tabs()` from `config.env` | high | The text the user sees and the command that runs are both filled before they are served, so "what you see is what runs" still holds |
| Names of the settings | `PG_FROM_MAJOR`, `PG_FROM_TAG`, `PG_MINOR_TAG`, `PG_TO_MAJOR`, `PG_TO_TAG`, `PG_REPO`; `PG_IMAGES` is built from them | high | Matches the plan's `PG_FROM_*`, `PG_TO_*` names; "TAG" says it is the image tag, not a version number |
| Defaults in Python? | None for the PostgreSQL ones: `content._pg()` stops with a clear message if `config.env` lacks the line | high | A default is a copy; `check.py` would flag it |
| Klio's `major: 17` | Follows `PG_TO_MAJOR` (same token), with a comment in `config.env` to test Klio before changing it | med | A separate Klio major would need its own catalog entry and tag; not needed while both are 17 |
| Enforcement | `check.py` fails when any other source file (`*.py`, `*.sh`, `*.js`, `*.html`, `manifests/*.yaml`) types one of the three tags; tests and fixtures are exempt | high | Rule 4 of `CLAUDE.md` (no copy of a value another file holds) |

## Line items (built, one commit)

1. `config.env`: the new lines and `PG_IMAGES` built from them (`bash -c '. ./config.env; echo $PG_IMAGES'` prints the same three images as before).
2. `app/content.py`, `app/content_more.py`: tokens in steps 1.6, 2.5, 3.x manifests, 6.1, 6.2 and the Klio manifests; `fill()` in `all_tabs()`; the `done` functions use the constants.
3. `app/check.py`: `version_copies()`.
4. `CLAUDE.md`: the trap about versions typed in several places is replaced by the new rule.

## Verification

- Rendered content before and after is byte-identical (`content.render()` dumped and compared against `HEAD`): the change moves values, it does not change any step.
- `check.py` passes, and fails when `app/_tmp_copy.py` types `16.4` (negative test, removed afterwards).
- NOT run: a full demo on other versions (that is part 2), provisioning with a changed `config.env`.

## Deferred (idea 11, part 2)

Starting on 17 and upgrading to 18 needs: CloudNativePG 1.30.1, the Barman Cloud plugin v0.15.1 and Klio v0.0.20 tested on 18 (not verified), and an image `18.x` pre-loaded. Marked "deferred" by the run: it cannot be verified without a long live test and the plan forbids guessing compatibility. After this change it is a config edit plus those tests.
