# Quake Dispatch

A GenLayer contract for retrospective earthquake-response exercises. A coordinator registers three distinct team wallets. GenLayer validators independently verify a reviewed earthquake in the USGS catalog before the contract opens role-specific work orders. Coordinators can return reports for correction and approve only the submitted revision.

## Consensus and state transitions

The leader and validators independently fetch the same USGS FDSN GeoJSON event from a fixed HTTPS endpoint. The validator checks the canonical event ID, review status, magnitude and catalog timestamps. Unavailable, malformed or inconsistent data fails closed.

An automatic catalog event remains `UNREVIEWED` and can be retried. A reviewed event is pinned to the observed catalog revision when activated or classified below policy.

| Reviewed magnitude | Result |
|---|---|
| Below 7.2 | `BELOW_POLICY`; no work orders |
| 7.2 to below 7.8 | `ACTIVE`; access review and communications check |
| 7.8 or higher | `ACTIVE`; both roles plus supply count |

These thresholds are exercise settings, not hazard estimates. The contract supports coordination drills, not live emergency dispatch. Report digests commit to external report bytes; approvals record a coordinator's review and do not independently prove real-world completion. Cases are isolated by coordinator and event ID.

## Call sequence

1. The coordinator calls `open_case(event_id, JSON.stringify([accessWallet, communicationsWallet, supplyWallet]))`. The returned key is `lowercaseCoordinator:event_id`.
2. Anyone calls `activate(key)`; read the result with `get_case(key)` at latest-final state.
3. Each assigned wallet calls `submit(key, role, sha256HexOfReportBytes)`.
4. The coordinator calls `review(key, role, revision, accept)`. A returned report requires a different digest and increments its revision. All verified roles close the case.

## Verification and examples

Deployed on Stable Studionet (Chain ID 61999) with `genlayer-js@2.0.0`.

- [Deployment record](deployment.json)
- [Finalized transactions, validator votes and state read-back](evidence/verification.json)
- [GenVM lint of the deployed source](evidence/lint-deployed.json)

The committed acceptance evidence covers a reviewed 7.5 event that closes after two verified tasks and a reviewed 7.0 event classified as `BELOW_POLICY`. Local unit tests use isolated fixtures and do not substitute for the committed chain evidence.

```sh
npm ci
npm test
npm run verify
python -m pip install genvm-linter==0.11.0
node scripts/lint-deployed.mjs
node examples/usage.mjs
node examples/usage.mjs us7000n7n8
```

To deploy a fresh instance and reproduce the chain scenario, run `node scripts/deploy.mjs`, `npm run live`, `node scripts/lint-deployed.mjs` and `npm run verify` on Stable Studionet. Use test GEN only. The live runner keeps its resumable journal and temporary signer material in the ignored `artifacts/` directory; these local files are not part of the published evidence.
