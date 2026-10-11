# Submission readiness

Target: a validated Development artifact by October 11–12. Registration/Development upload close is October 12, 23:59 AoE (**October 13, 17:29 IST**). Refreshed FAQ additionally says last Development runs start by **October 12, 20:00 UTC (October 13, 01:30 IST)**; clarify pending-run scheduling now. Final closes October 25, 23:59 AoE. Check the authenticated website for availability and dated amendments.

## Accounts and access

- [x] User reports website registration/team/captain/Track 1 prerequisites complete; authenticated designated account/allowance inspected for the first upload on October 9. Current details require rechecking.
- [x] Designated CodaBench account ready; Track 1 entry requested (user report, October 9).
- [x] Track 1 approval and visible Development upload area confirmed by user on October 9. Public overview/Submission Format and the first upload's authenticated account/allowance inspected; current allowance remains unchecked.
- [x] Team Number 709 and local Team Key availability confirmed by user; key never shared in chat.
- [x] Baseline submission 970160: user ran the official hidden-prompt packer; its Team 709 ZIP exists and passes local checks. Root never read or entered the Team Key. The new candidate ZIP is pending.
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
- [x] Candidate suite: Windows 111 passed/3 skips/91 subtests; Linux release 110 passed/4 host-tooling skips/91 subtests. Baseline results remain recorded separately in EXPERIMENTS.md.
- [x] Public deterministic example verified with adapted host path bindings: 14 passed, 1 skipped. This does not establish Docker/full-gate or House-use compliance.
- [ ] Real House practice attempt completed and checked; mock results clearly labeled.
- [x] Synthetic restricted runtime verified on hosted Linux: non-root UID 65534, read-only root, `/tmp` 64 MiB/noexec, bounded processes/files, both output mounts; confinement/numerical/log/timeout probes pass. Organizer-host support remains unverified.
- [x] Output safety validation implemented/unit-tested; synthetic output has only its declared deliverable. Size/name/depth/link/special-file restrictions covered; this does not prove financial correctness.
- [ ] Public checker reward and pytest failures inspected; checker exit zero alone is insufficient.

## Baseline image and descriptor (submission 970160)

- [x] Participant code license selected by user: MIT, October 9. ChatGPT/Codex development assistance disclosed; actual third-party metadata/notice availability reviewed and recorded.
- [x] User approves prepared private GHCR build/test/push, October 9. Public visibility or organizer-confirmed confidential handoff remains separate.
- [x] Release and anonymous-pull workflows prepared; manual only, exact source/digest inputs, 25-minute caps, small one-day evidence. Runs 37833749802 and 37835983532 passed every stage.
- [x] Chosen root LICENSE added, Docker allowlist updated, `/opt/agent/LICENSE` copy/hash verified in the actual release image.
- [x] Actual offline inventory reviewed: 29 Python/97 Debian packages and retained notice paths, all nine participant file hashes match. This is metadata/notice-availability evidence, not a legal audit; dependency terms remain separate.
- [x] Image privately pushed and registry digest recorded in EXP-20261009-003; package API confirms private, tested/pushed image IDs match.
- [x] User approved public package visibility and source exposure; GitHub confirms public container, repository API confirms private source.
- [x] Actual image digest recorded; public anonymous pull from empty Docker credential directory passed for sha256:79781f85dadabaab2621c12fa475948d6bfbcff2761b3214787089765c2b43ee.
- [x] Portable Python 3.13.7 and `.venv313` provisioned; released toolkit v2.6.0 installed; contract version 1.1.0 and exemplar card verified.
- [x] Local packaging compatibility validated with canonical schema/parser on the real ZIP, after actual license/team/image values existed. Organizer proof authentication/acceptance remain pending.
- [x] Ten-field real descriptor preparation body created from verified public image and MIT; schema validated, two toolkit-derived fields omitted. This is not the sealed descriptor yet.
- [x] Synthetic official packer/tamper tests and real ZIP checker pass. Root rerun and independent audit confirm exact members, schema/parser, self-digest and claim byte binding; HMAC authentication remains organizer-only.
- [x] Actual sealed Development descriptor uses `agenthon2026-coding-dev`, `coding`, `dev`, `api`, interface `2.0` and truthful five-field House disclosure.
- [x] Actual sealed descriptor matches prepared fields plus toolkit-derived alias/digest, with no extra fields; image matches anonymous-pull evidence.
- [x] Derived alias obtained by official pack command: `team-ba5b435b23a5f0cc033588de481981e0`. It has not been authenticated against the registered key by organizers yet.
- [x] User ran `python -m qfbench2_common.cli submission pack --descriptor runs/dev-submission/descriptor-body.json --team-number 709 --out runs/dev-submission/submission.zip` after the descriptor preparation, then the checker. Preparation body remains unchanged.
- [x] Real ZIP has exactly toolkit-generated `submission.json` and `team-claim.json` at root; neither member has a key/credential field or image layers. Public proof is bound to these descriptor bytes. ZIP 1,213 bytes/SHA256 `9860e91c626f098263c0ecff306e83881a11fabaa62060e6a09f4a2cc5a353ee`; EXP-20261009-006 records evidence.

## Upload and verification

- [x] Candidate source `923db91` passed no-publish Linux run38071411004 and local evidence readback; all86 public inspections completed,208/226 files,zero reader errors. This is input/runtime compatibility, not finance performance.
- [x] Candidate923db91 published after concrete approval in release38072118037; inventory/provenance verified. Digest ending2e2ce3a39866...c0c647a1 anonymously pulled in38072466285; tested/pushed/pulled IDs match. Evidence readback and independent audit passed. Exact digest is recorded in EXPERIMENTS.md.
- [x] Actual candidate ZIP generated and validated October 11/12: 1,213 bytes, SHA256 `9ff3ffd20e1d6e7292bc0bce2c77198d5f8b0a740d2339cc7bb796a3c4652466`; schema/Team 709 byte binding/prepared-body match pass. Baseline ZIP preserved. HMAC authenticity remains organizer-only.
- [x] User requests agent upload October 11/12; agent performed none due browser verification block and then existing-upload triage. User-pasted statuses: 977195 Submitting, 975357 Cancelled; daily 1/1, total 3/23. Exact uploaded bytes/current live state not independently verified.
- [ ] Organizers confirm 977195 intake/scheduling and explain 975357 cancellation; key-free draft prepared, not sent. Avoid another attempt meanwhile.
- [ ] Confirm last-run scheduling against refreshed FAQ: October 12, 20:00 UTC (October 13, 01:30 IST) run-start cutoff, earlier than general upload close.

- [x] User approved the first concrete ZIP upload on October9; subsequent artifacts still require approval.
- [x] First upload used designated account sanchayata-nayal and Development; submission970160, initiallySubmitting, October9 01:58IST; receipt saved.
- [ ] Admissibility and evaluator feedback reviewed; official acceptance/score kept separate from local tests.
- [x] User reports first score0.0581 and leader0.7674 on October10; logs withheld. This does not establish independently inspected task verdicts or candidate improvements.
- [ ] Respect T1 limit: one Development upload/team/day, 23 total. Held/cancelled uploads count; platform `Failed` uploads do not. Local validation/packing consume none.
- [ ] Final portal/instructions checked before the one designated Final upload; no separate participant Verification upload assumed.

Official references: [submission guide](https://www.agenthon.net/guides/submission-format/), [Track CLI](https://github.com/Agenthon-2026/track1-coding-public/blob/main/SUBMISSION_CLI.md), [House model](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/HOUSE-MODEL.md), [runtime](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/DEVELOPMENT-RUNTIME.md), [team proof](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/starter-packs/track1/TEAM-CLAIM.md).

Linux validation: repository/source push/checks, MIT/private release, public container visibility and anonymous-pull checks were explicitly authorized. Included allowance and $0 paid-overage stops were verified before dispatch. Baseline release/pull 37833749802/37835983532 and candidate release/pull 38072118037/38072466285 passed; actual evidence is recorded in EXPERIMENTS.md. Synthetic/mocked checks do not establish genuine House task performance. First ZIP upload was approved and created 970160. Candidate publication/pull and later upload requests were authorized; no agent upload occurred. Resolve reported 977195/975357 with organizers before another attempt; future distinct artifacts still require concrete approval.
