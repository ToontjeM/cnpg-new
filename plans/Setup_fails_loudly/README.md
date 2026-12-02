# Plan: Setup that fails loudly (ideas 3 and 12)

**Maturity: Medium (built unattended with `/get-lucky` on 2026-12-02, at maturity Low, on Stephen's explicit request).** Evidence: `COMMENTS.md` #1, #3, #7 and Part 5. Work package: `Implementation plan.md`, WP2.

## Decisions (answered by the run, 2026-12-02)

| Question | Decision | Confidence | Why |
| :-- | :-- | :-- | :-- |
| Make `age` optional or generate the key in a container? | Optional: provisioning skips the Klio key with a warning when `age` is missing; step 7.1 is blocked with a reason that says what to run | high | Smallest change; a container image would be a new dependency (rule 3) |
| Does Klio accept a key format other than Age? | Not checked, not needed for this change | low | Only matters if Age is dropped later |
| Inherited `KUBECONFIG` | Ignored: `app/server.py` and `app/reset.sh` always use `state/kubeconfig` (`lib.sh` already did) | high | A stray variable pointed the server at another project's cluster (COMMENTS #3) |
| `reset.sh` timeouts | Every delete that can time out reports it with a `!` line, and the script exits 1 | high | The operator and CRD deletes were silent (COMMENTS #7) |
| Folder of the old `../cnpg` demo | Unknown; README keeps the script-to-tab mapping as history, `CLAUDE.md` no longer says "do not change that folder" (commit `92b41f2`) | med | The folder does not exist in `~/Code/` |

## Alternatives rejected

- `age` in a one-off Docker container: new image to pull, behaviour on Apple Silicon unchecked.
- Dropping Age for another key type: Klio's accepted formats unchecked.

## Line items (all built, one commit; the docs part is in `92b41f2`)

1. `00-provision.sh`: `HAVE_AGE`, the Klio key block runs only when `age` exists, a warning otherwise. README prerequisites say `age` is optional.
2. `app/content.py`, `app/server.py`: requirement `klio_key` (the two secrets in namespace `klio`) in `REQS`, `NEEDS["7.1"]`; the server sends the names of the secrets in `klio` inside `_names`.
3. `app/server.py`, `app/reset.sh`: no inherited `KUBECONFIG`.
4. `app/reset.sh`: `bad()` reports a timed-out or failed delete and the script exits 1.

## Verification

- Run: `python3 app/check.py` (wiring), `bash -n` on every script, a Python check that 7.1 is blocked with the key message when `klio_secrets` is empty and free when both secrets exist.
- NOT run: provisioning without `age` on a real machine, `reset.sh` against a real cluster, a hand-started `python3 app/server.py` with a foreign `KUBECONFIG`. No demo cluster existed.
