# Submission readiness

Target: a validated Development artifact by October 11–12. Registration/Development closes October 12, 23:59 AoE (**October 13, 17:29 IST**); Final closes October 25, 23:59 AoE. Check the authenticated website for portal availability and dated amendments.

## Accounts and access

- [x] User reports website registration/team/captain/Track 1 prerequisites complete; authenticated pages have not been independently inspected.
- [x] Designated CodaBench account ready; Track 1 entry requested (user report, October 9).
- [x] Track 1 approval and visible Development upload area confirmed by user on October 9. Public overview/Submission Format inspected; authenticated account details remain unchecked.
- [x] Team Number 709 and local Team Key availability confirmed by user; key never shared in chat.
- [ ] Real Team Key entered only in the official packer's trusted hidden terminal prompt.
- [ ] Authenticated Development competition link, remaining upload count and day boundary confirmed.
- [x] Public competition URL supplied and Submission Format inspected: https://www.codabench.org/competitions/17765/#/pages-tab. Organizer dispatch is manual; uploaded ZIPs are public.
- [x] Official House runtime injection/offline limits reviewed: evaluator supplies endpoint/model/per-unit token/proxies; local House access is not a documented packaging prerequisite. Authenticated participant notices still need checking.

## Agent and validation

- [x] Synthetic exact CLI `solve --task-dir /input --out /app/output` passes with a compatible local HTTP mock; exit 0 and exact declared toy deliverable. Genuine task correctness remains unverified.
- [ ] Genuinely use House to solve the current task; no prepared same-task answers, hidden assets, external models or runtime downloads.
- [x] Actual HTTP client uses injected endpoint/name/token, `/v1/chat/completions`, bearer auth and fixed sampling with no vendor-side tools; synthetic request assertions and loopback NO_PROXY test pass. Organizer proxy route remains untested.
- [x] Request accounting and bounded wall time implemented/tested; default eight requests, hard cap 25, output cap 4,000. Genuine admitted-request logs remain unavailable.
- [x] Build Linux/amd64; interface label 2.0 and no VOLUME, including inheritance; verified on actual release and anonymous-pulled image.
- [x] Dependencies/participant files baked in; actual versions/license metadata/notice paths and file hashes recorded in private-release inventory.
- [x] Latest host suite: Windows 79 passed/2 link-creation skips/86 subtests; Linux release 80 passed/1 intentional inventory-host skip/86 subtests.
- [x] Public deterministic example verified with adapted host path bindings: 14 passed, 1 skipped. This does not establish Docker/full-gate or House-use compliance.
- [ ] Real House practice attempt completed and checked; mock results clearly labeled.
- [x] Synthetic restricted runtime verified on hosted Linux: non-root UID 65534, read-only root, `/tmp` 64 MiB/noexec, bounded processes/files, both output mounts; confinement/numerical/log/timeout probes pass. Organizer-host support remains unverified.
- [x] Output safety validation implemented/unit-tested; synthetic output has only its declared deliverable. Size/name/depth/link/special-file restrictions covered; this does not prove financial correctness.
- [ ] Public checker reward and pytest failures inspected; checker exit zero alone is insufficient.

## Image and descriptor

- [x] Participant code license selected by user: MIT, October 9. ChatGPT/Codex development assistance disclosed; actual third-party metadata/notice availability reviewed and recorded.
- [x] User approves prepared private GHCR build/test/push, October 9. Public visibility or organizer-confirmed confidential handoff remains separate.
- [x] Release and anonymous-pull workflows prepared; manual only, exact source/digest inputs, 25-minute caps, small one-day evidence. Runs 37833749802 and 37835983532 passed every stage.
- [x] Chosen root LICENSE added, Docker allowlist updated, `/opt/agent/LICENSE` copy/hash verified in the actual release image.
- [x] Actual offline inventory reviewed: 29 Python/97 Debian packages and retained notice paths, all nine participant file hashes match. This is metadata/notice-availability evidence, not a legal audit; dependency terms remain separate.
- [x] Image privately pushed and registry digest recorded in EXP-20261009-003; package API confirms private, tested/pushed image IDs match.
- [x] User approved public package visibility and source exposure; GitHub confirms public container, repository API confirms private source.
- [x] Actual image digest recorded; public anonymous pull from empty Docker credential directory passed for sha256:79781f85dadabaab2621c12fa475948d6bfbcff2761b3214787089765c2b43ee.
- [x] Portable Python 3.13.7 and `.venv313` provisioned; released toolkit v2.6.0 installed; contract version 1.1.0 and exemplar card verified.
- [ ] Full packaging compatibility validated with canonical fixture/parser; descriptor prepared only after actual license/team/image values exist.
- [x] Ten-field real descriptor preparation body created from verified public image and MIT; schema validated, two toolkit-derived fields omitted. This is not the sealed descriptor yet.
- [x] Synthetic official packer works on Windows; local ZIP checker covers exact members, schema/parser, self-digest, claim byte binding and tamper cases. HMAC authentication remains organizer-only; no real participant ZIP created.
- [ ] Development descriptor uses `agenthon2026-coding-dev`, `coding`, `dev`, `api`, interface `2.0` and truthful five-field House disclosure.
- [x] Preparation body has real digest/license and no fabricated alias/extra fields; final sealed ZIP validation still pending.
- [ ] Derived alias obtained automatically by the official pack command; no separate alias command required.
- [ ] Packed after last descriptor change: `python -m qfbench2_common.cli submission pack --descriptor runs/dev-submission/descriptor-body.json --team-number 709 --out runs/dev-submission/submission.zip` (hidden Team Key prompt).
- [ ] ZIP contains toolkit-generated `submission.json` and `team-claim.json`; no Team Key, registry credentials or image layers. Uploaded ZIP/proof are public; proof is bound to this descriptor's bytes.

## Upload and verification

- [ ] User approves the concrete ZIP/image before upload.
- [ ] Correct designated account and Development portal used; submission ID and visible status recorded.
- [ ] Admissibility and evaluator feedback reviewed; official acceptance/score kept separate from local tests.
- [ ] Respect T1 limit: one Development upload/team/day, 23 total. Held/cancelled uploads count; platform `Failed` uploads do not. Local validation/packing consume none.
- [ ] Final portal/instructions checked before the one designated Final upload; no separate participant Verification upload assumed.

Official references: [submission guide](https://www.agenthon.net/guides/submission-format/), [Track CLI](https://github.com/Agenthon-2026/track1-coding-public/blob/main/SUBMISSION_CLI.md), [House model](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/HOUSE-MODEL.md), [runtime](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/DEVELOPMENT-RUNTIME.md), [team proof](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/starter-packs/track1/TEAM-CLAIM.md).

Linux validation: repository/source push/checks, MIT/private release, public container visibility and anonymous-pull checks were explicitly authorized. Included allowance and $0 paid-overage stops were verified before dispatch. Release run `37833749802` and anonymous pull run `37835983532` passed all stages; evidence saved/read back locally. See `EXPERIMENTS.md`. Synthetic/mocked checks do not establish genuine House task performance. Competition upload still requires separate approval.
