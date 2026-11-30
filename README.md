# Quake Dispatch

A contract for retrospective earthquake response exercises. An exercise
coordinator lists three distinct team wallets. One wallet is assigned per role.
The contract opens the appropriate set of work orders only after GenLayer
validators agree on a reviewed earthquake in the USGS catalog. A coordinator
can return a report for correction and must approve each exact revision before
the exercise is closed.

## Consensus and states

The leader and each validator independently fetch the same USGS FDSN GeoJSON
event from a fixed HTTPS endpoint. The validator requires exact equality
of canonical event ID, review status, magnitude and catalog timestamps.
Unexpected or unavailable data fails closed. An automatic event leaves the
case `UNREVIEWED`; anyone may retry. A reviewed event stays pinned at the
observed catalog revision once activated or classified below policy.

| Reviewed magnitude | Result |
|---|---|
| Below 7.2 | `BELOW_POLICY`; no work orders |
| 7.2 to below 7.8 | `ACTIVE`; access review and communications check |
| 7.8 or higher | `ACTIVE`; both roles plus supply count |

These thresholds are exercise settings, not hazard estimates. The contract
is for coordination drills, not live emergency dispatch. The report digest
commits to external report bytes; approvals attest to the coordinator's review
and do not establish real-world completion independently. Cases are isolated by
coordinator and event ID. The coordinator has no duty to close a case.

## Call sequence

1. Coordinator calls `open_case(event_id, JSON.stringify([accessWallet, communicationsWallet, supplyWallet]))`.
   It returns `lowercaseCoordinator:event_id`.
2. Anyone calls `activate(key)`. Read `get_case(key)` at latest-final.
3. Each assigned wallet calls `submit(key, role, sha256HexOfReportBytes)`.
4. Coordinator calls `review(key, role, revision, accept)`. A returned report requires
   a different digest and increments its revision. All verified roles close the case.

## Verification

Stable Studionet 61999, with `genlayer-js@2.0.0`.
See [deployment](deployment.json), [live operations](evidence/live.json),
[finalized receipts and state](evidence/verification.json) and
[GenVM lint of the deployed source](evidence/lint-deployed.json).
The live example uses historical events and explicitly marked drill report files.

```sh
npm ci
npm test
node examples/usage.mjs
node examples/usage.mjs us7000n7n8
npm run verify
python -m pip install genvm-linter==0.11.0
node scripts/lint-deployed.mjs
```

Local tests use isolated fixtures. To deploy and run the chain scenario, use a
fresh working copy without the generated deployment and evidence files, then
run `node scripts/deploy.mjs`, `npm run live`, the deployed-source lint, and
`npm run verify`. Use test GEN only. Keep the local journal and disposable
signers until the run finishes to resume recorded hashes.
