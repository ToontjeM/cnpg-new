# Plan: Live graph states: platform status words, Klio box, ObjectStore chip, header line (ideas 2, 7 first part, 13 phase 1)

**Maturity: Medium (built unattended with `/get-lucky` on 2026-12-02, at maturity Low, on Stephen's explicit request).** Evidence: `COMMENTS.md` #9, #28, #29; the modern demo's status table (`~/Code/se-demos-k8s-cnpg-modern/README_DEV.md`). Work package: `Implementation plan.md`, WP3.

## Decisions (answered by the run, 2026-12-02)

| Question | Decision | Confidence | Why |
| :-- | :-- | :-- | :-- |
| Words on platform chips | `starting`, `not ready`, `crash looping Nx`, `image pull failing`, `terminating`; a healthy chip says nothing (Klio keeps its node name) | high | The modern demo's table, reduced to what the pod state already carries |
| `starting` vs `not ready` | `starting` while Pending, creating, or younger than 30 s; `not ready` after that | med | The modern demo uses a threshold too; 30 s is a guess |
| Klio box | Solid teal frame when ready, dashed gold with `tier 1 · starting` when not | high | Gold dashed already means "starting" elsewhere (#28) |
| Arrow colors | Legend line only, no change to the arrows (default of the plan) | med | Stephen asked "why, and is it necessary", not for a change |
| ObjectStore | One chip per store in the Platform strip: name and the bucket read from `destinationPath`; the S3 box uses the same bucket | high | The graph showed a name typed into `live.js` (#9) |
| Header line | `N/M instances ready · primary X` for the first cluster | high | |

## Alternatives rejected

- Drawing the S3 box before a cluster exists (option 2 of #9): bigger change, the chip answers the comment.
- Different line styles for the Barman and Klio arrows: more drawing code, not asked for.
- `no pod` word: the page only knows the pods that exist; an absent operator already shows as "not installed" in the pills.

## Line items (all built, one commit)

1. `live.js`: pure `statusWord(p)`, used by `updatePlatformPod`; a `crashing` class (coral) for crash looping.
2. `live.js`: Klio box from the pod state; legend note on the arrow colors.
3. `server.py`: `stores` (`store_chips`) in the state; `live.js`: `updateStoreChip`, bucket in the S3 box from the store.
4. `live.js`, `app.css`: header chip.

## Verification

- `node app/tests/render_check.js`: 13 scenarios, 4 new (status words, Klio frame, ObjectStore chip with another bucket, header chip).
- Live, 2026-12-02: after steps 1.1, 1.3, 1.5, 1.6, 1.7 run through `/api/run`, `/api/state` carries `stores: [{barman-store, barman-bucket, https://rustfs.default.svc:9000}]`.
- NOT run: the page itself in a browser (no browser was used), the operator upgrade step 6.4 (`old pod terminating` was not built: the state has no count of other terminating pods), a crash-looping pod on a real cluster.
