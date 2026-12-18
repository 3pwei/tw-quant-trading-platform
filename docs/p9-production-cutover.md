# P9 Production Cutover — review gate

> Historical migration-oriented flow. The current showcase-only Production uses
> [P9 PoC clean Production deployment](p9-poc-clean-deployment.md), which creates a
> fresh DB and retains a separate two-database Legacy recovery set. Do not dispatch
> this migration flow for the clean PoC decision.

This PR prepares a manual workflow. Merging is not authorization to dispatch.
No Production run, live order, live canary, Legacy retirement or P10 is part of
this change. P8 remains complete.

## Fixed artifact and control-plane identities

`deploy/production/approved-p8.json` binds the exact P8 source
`fac88646fe2f40680c60f8d61c7da385ae7f91b0`, Candidate #21 run `37459015384`,
Staging #16 run `37462725158`, manifest checksum and GitHub artifact ZIP digests.
The acceptance archive contains four individually pinned files. The ledger and
manifest hashes must agree with the acceptance report. Expired/missing artifacts
fail; replacing them, rerunning Candidate or rebuilding is not a fallback.

The shared P9 evidence gate requires at least 1,800 elapsed seconds (30 minutes)
of accepted P8 soak, with a maximum sample gap of 30 seconds. It still requires
the exact artifact identities, checksums, successful report and source binding.

Production deploys runtime A (`known_good`), which is the final P8 rollback/soak
release, and the exact accepted gateway image. Runtime B remains recorded in the
pinned manifest but is not a Production rollback target. The rollback target is
Legacy Production revision `683bb4ebc4c4980480a4786136701ff458338a14`.

The workflow/control source SHA after merge differs from the runtime SHA. Both
must have successful latest exact-master push CI and Security runs. The dispatch
control SHA must still be master immediately before host writes. The source must
be its ancestor. No runtime, Dashboard, Core or Private Strategies bytes change.

Confirmation must be exactly:

```text
DEPLOY production fac88646fe2f40680c60f8d61c7da385ae7f91b0 candidate 37459015384 manifest b28e818cbc42be8c6b5159c88420fd9b42b1b1967e3fbe1543066ef5e49d3a60
```

## First-time Production prerequisite provisioning

The manual `Production Prerequisite Provision` workflow is the reviewed first-time
writer for `/srv/trading-platform-production`. Merging its source is not
authorization to dispatch it. It requires exact current master CI/Security, the
`lightsail-production` environment, and confirmation
`PROVISION production prerequisites <exact-master-sha>`.

The new runtime config source of truth is explicit Production-only environment
secrets, never repository examples or Staging bytes:
`PRODUCTION_MARKET_ENV_B64`, `PRODUCTION_EXECUTION_ENV_B64`,
`PRODUCTION_GATEWAY_ENV_B64`, `PRODUCTION_PROVIDER_FACTORY_B64`, and
`PRODUCTION_REPLAY_CSV_B64`. Their decoded contents are sent only through SSH
stdin and are never logged. Missing, malformed, or ambiguous source material
blocks provisioning instead of generating or guessing values.

Host validation failures return only an allowlisted `status: BLOCKED`, `stage`,
and `reason` JSON document and exit nonzero. The runner checks the exact schema,
reason/stage pair and exit status before recording it. For example, an existing
root reports `prepare / production-root-exists`, a busy deployment lock reports
`lock / deployment-lock-unavailable`, and a failed snapshot reports
`snapshot / sqlite-snapshot-failed`. Unknown host exceptions become
`host / host-provision-failed`; transport/bootstrap failures remain
`ssh-provision-failed`. No raw stderr, exception message, source config or
traceback is exposed. A BLOCKED result is not evidence of zero host writes or
permission to retry: inspect the failure stage and publication state first.

Provisioning takes the existing Legacy deploy lock, refuses an existing final
root, revalidates the exact Legacy revision, running container/image identities,
current Shioaji provider, disabled/locked execution and zero order/cancel calls.
It reconstructs a stable committed SQLite image entirely in RAM from the existing
database/WAL, requires integrity PASS and all execution targets locked, seals the
Legacy config archive and exact local image archives, validates the resulting
rollback inventory with the same P9 validators, then publishes the completed tree
with no-replace atomic rename. Legacy containers, images, configs, volumes, and
database bytes are not stopped, restarted, replaced, or modified.

The provisioning workflow does not set approval variables and does not dispatch
inventory, preflight, cutover, or P10. After a separately authorized successful
provisioning run, the independent read-only approval inventory must capture and
review the five config hashes and rollback inventory hash before approval variables
may be configured.

## Refreshing an existing rollback snapshot

See [Versioned rollback refresh](production-rollback-refresh.md) for the separate,
manually authorized snapshot writer. It preserves old evidence, requires renewed
rollback digest approval, and retains all stale-backup and quiescence gates.

## Separate Production prerequisites

These prerequisites must be prepared and separately reviewed before a future
dispatch. This PR does not provision them or assert they already exist.

Use GitHub environment `lightsail-production`, with Production-only credentials:

- Secrets `PRODUCTION_SSH_PRIVATE_KEY`, `PRODUCTION_SSH_HOST_KEY`.
- Variables `PRODUCTION_HOST`, `PRODUCTION_USER`,
  `STAGING_HOST_IDENTITY` (the actual Staging host, which must differ),
  `PUBLIC_DASHBOARD_URL` (the existing HTTPS Production origin).
- `PRODUCTION_APPROVED_CONFIG_SHA256_JSON`: approved SHA256 values keyed by
  `market.env`, `execution.env`, `gateway.env`, `factory`, `replay.csv`.
- `LEGACY_ROLLBACK_INVENTORY_SHA256`: approved SHA256 of the sealed rollback inventory.

Host files are independently provisioned under `/srv/trading-platform-production`.
The root and its `config`, `provider`, `rollback` directories must be root-owned
mode 700. The separate host transaction has a 15-minute deadline; TERM invokes
compensation, with an additional 90 seconds before forced termination.
Config files are regular, root-owned mode 400/600 files in `config/`; factory is a
regular UID 10001-owned mode 400/600 file at `provider/factory`. Symlinks and
Staging paths/config markers are rejected. Market must enforce Production
Cloudflare authentication/authorization and declare the pinned provider digest.
The independently provisioned `config/replay.csv` must be UID 10001-owned mode
400/600 and its checksum must match its approved sealed inventory digest.

**Capability review gate:** the current approved broker-capable P8 is Platform
`fac88646fe2f40680c60f8d61c7da385ae7f91b0`, Candidate #21 run `37459015384`,
Staging #16 run `37462725158`, with Shioaji exactly `1.7.4`. These accepted
immutable images include the verified Shioaji SDK capability. Production must
preserve the provider observed in its current running market container:

- Current Shioaji requires the exact approved Shioaji capability binding to that
  Platform, Candidate/Staging artifacts and known-good Runtime A, including the
  approved version and capability labels. Missing or mismatched approval fails
  closed with `accepted-runtime-market-capability`.
- Replay/mock requires active
  `MARKET_REPLAY_CSV=/run/production-market/replay.csv`; its checksum must match
  the existing Production replay source and the approved inventory.
- Unsupported providers fail closed with `accepted-runtime-market-capability`.

For Shioaji, `replay.csv` remains checksum-verified sealed fallback inventory
only; it is **not the active market source**. Do not change the current provider
to replay to bypass the capability gate. This PR never installs packages or
rebuilds the approved images to bypass it.

Both new services use `/data/platform.sqlite3`; worker uses the generation-health
path `/run/tw-quant-execution/health.json`. Worker must set
`BROKER_PROVIDER=disabled` and `LIVE_TRADING_ENABLED=false`. All live/shadow,
canary, auto, guardian and broker-read-only flags must be false; live confirmation
must be empty. No broker credential mount is added. The factory is the separately
provisioned Production reference to the already-built provider, not a Staging
secret transfer. Shioaji capability is market-data-only; no execution credentials
or Shioaji execution/broker mode are enabled, and real-order execution remains
disabled.

`rollback/rollback.json` is root-owned mode 400/600, with this schema:

```json
{
  "schema_version": 1,
  "revision": "683bb4ebc4c4980480a4786136701ff458338a14",
  "domain": "tmf.milespapa.com",
  "record_sha256": "<SHA256 of existing Legacy deployments/current.env>",
  "containers": {
    "market-api": {"id": "<exact 64-hex container ID>", "image_id": "sha256:<local image ID>", "config_digest": "sha256:<original config bytes hash>"},
    "execution-worker": {"id": "<exact 64-hex container ID>", "image_id": "sha256:<local image ID>", "config_digest": "sha256:<original config bytes hash>"},
    "gateway": {"id": "<exact 64-hex container ID>", "image_id": "sha256:<local image ID>", "config_digest": "sha256:<original config bytes hash>"}
  },
  "files": {
    "data.sqlite3": "<SHA256>",
    "config.tar": "<SHA256>",
    "image-market-api.tar": "<SHA256>",
    "image-execution-worker.tar": "<SHA256>",
    "image-gateway.tar": "<SHA256>"
  }
}
```

All listed backup files reside in `rollback/`, root-owned mode 400/600. Image
archives are independent single-image `docker image save` archives, whose actual
config bytes are hashed with the existing offline P8 helper. `config.tar` is an
uncompressed archive of exactly the four regular Legacy
`config/{compose,market,execution,gateway}.env` files under `/opt/tw-quant`,
matching current bytes. The Legacy approved revision uses root `/opt/tw-quant`
and Compose project `tw-quant-lightsail`; it is not the newer Public repository
Production root/project. The exact worker database path is read from its retained
container config, never guessed from the new runtime filename. Current market and
worker must share that same database; separate databases require a separately
reviewed migration and are rejected rather than silently dropping market/user state.
`data.sqlite3` is a consistent SQLite backup with integrity PASS and all execution
targets locked. Its complete logical table/schema inventory must match current
Production during read-only preflight **and again after stopping Legacy**. Any
intervening application write fails before deploying the candidate and resumes
Legacy. A fresh, quiescent backup window is therefore required; no stale-backup
or data-loss exception is permitted.

## Market-only Shioaji approval

`market_capabilities.shioaji` is P9 metadata outside the immutable schema-2
Candidate manifest. It approves only Shioaji 1.7.4, with exact Platform SHA,
Candidate/Staging run IDs, both artifact IDs/ZIP digests, manifest/acceptance file
checksums and known-good Runtime A identities. Missing, old or mismatched bindings
fail `accepted-runtime-market-capability`; provider support is not an allowlist.
Runtime labels must be `io.tw-quant.capability.market.shioaji=true` and
`io.tw-quant.shioaji.version=1.7.4`. No new P8 cycle is needed for this metadata.

Production market configuration must preserve the current provider. Shioaji requires
`MARKET_DATA_PROVIDER=shioaji`, `PLATFORM_ENVIRONMENT=production`,
`PLATFORM_AUTHORIZATION_MODE=enforced`, `MARKET_ACCESS_MODE=cloudflare`, nonempty
`MARKET_SJ_API_KEY`/`MARKET_SJ_SECRET_KEY`, and `MARKET_SJ_PRODUCTION=true`.
These credentials belong only to market.env; values never reach evidence/logs.
The separately sealed replay.csv remains checksum-verified, read-only fallback
inventory and is not required as Shioaji's active source. Replay/mock still requires
its active source path/hash and independent Production bytes.

Execution must have `BROKER_PROVIDER=disabled` and explicit false values for
`LIVE_TRADING_ENABLED`, `LIVE_CANARY_ENABLED`, `LIVE_AUTO_ENABLED`,
`LIVE_POSITION_GUARDIAN_ENABLED`, `LIVE_BROKER_READ_ONLY_ENABLED`, with no live
confirmation. Worker health must remain locked, disabled and zero order/cancel.
Shioaji execution is rejected, including broker mode in any config. Existing
owner, auth, host/path, config, rollback and SQLite isolation checks stay enforced.

## Transaction and recovery

1. Verify exact tree, manual identity, master gates, P8 workflow/artifact identities,
   ZIP checksums, each acceptance file checksum and provenance before host access.
2. Run reviewed preflight from stdin without writing Production files. Verify
   current Legacy git/record/container/image identities, health/locked zero-call
   worker, independent config/secrets, image backups and SQLite state.
3. Recheck master gates before control bundle upload. Under the same host lock as
   the Legacy deploy workflow, repeat host preflight, write an fsynced recovery
   journal, and stop the original containers without deleting them or volumes.
4. Recheck database continuity after stopping Legacy. Pull pinned image references;
   verify canonical registry/config digests, source and Core/Private Strategies/P7
   labels. Before any forward directories/data/Compose deployment, check the bound
   Shioaji capability labels and run the reviewed P8 capability probe against the
   inspected image content ID with `--network none`, no credentials, login or broker
   calls. New builds require fresh Candidate and P8 acceptance before cutover. Installed Shioaji must be exactly 1.8.1; mismatches fail
   `accepted-runtime-market-capability`. Registry auth is temporary and removed.
5. Copy only the verified Production backup into a newly created P9 data directory;
   create independent health/gateway directories and copy TLS state from the
   stopped Legacy gateway volumes without changing the original volumes. There is
   no build step, build context or mutable-tag fallback.
6. Validate Production config and Caddy overlay, deploy with `--no-build --pull
   never`, require actual health, locked/disabled worker and zero order/cancel calls.
7. Restart and require same container/image identities, new process generation,
   fresh heartbeat and unchanged durable targets/orders/outboxes/fills/positions/locks.
   Complete database inventories are retained in evidence; ordinary market-table
   updates during runtime/restart are permitted. Full-table equality remains
   mandatory for the backup/preflight/quiescence data-loss gates.
   Live reconciliation is explicitly not applicable while disabled; durable
   reconciliation and generation checks remain required.
8. Verify HTTPS/auth boundaries locally and the formal public origin from the
   external runner while retaining the same host flock. The authenticated SSH
   session supplies an exact-manifest acknowledgement; a negative/missing response
   fails and compensates. Only then reverify unchanged runtime, Legacy rollback
   identity/config and write acceptance. There is no unlocked finalize window.

The accepted P8 gateway has a Staging Caddyfile embedded in its image. Production
mounts a reviewed Production Caddyfile preserving the existing TLS, forward-auth,
public Demo exceptions, security headers and request limits. This is an explicit
Production configuration overlay, not an image rebuild or direct Staging ingress
reuse. The healthcheck retains its five-second timeout and requires healthy.

On the first forward failure, do not advance or rerun. Evidence capture, validation
and publication failures also invoke recovery; publication is not retried. Stop only P9 containers and
start the exact retained Legacy container IDs. Verify their original image IDs,
revision, record/config bytes, HTTPS health, worker lock/zero calls and durable
state. No git reset, Legacy rebuild, tag re-resolution or restore into Legacy data
occurs. Original mounts/data remain untouched. The external runner also verifies
the recovered public origin. Failed acceptance is removed; failure/rollback
reports remain. Recovery is independently invoked after a failed/interrupted SSH
transaction using the fsynced journal and sealed inventory. Recovery failure is a
hard failure; manual incident recovery is required if SSH/host/storage itself is
unavailable. Do not remove the retained Legacy containers, images, volumes or
backup archives after success; that belongs to a separately authorized P10.

Acceptance is stored separately in `/srv/trading-platform-production/acceptance.json`;
Legacy git and deployment record remain intact as recovery provenance. The P9
record identifies the runtime source, control/master gates, manifest, backup,
pre/post restart observations and external runner gate. Uploaded evidence contains
only selected sanitized JSON, never secrets, databases, logs or backup archives.
