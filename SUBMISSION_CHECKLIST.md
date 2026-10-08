# Submission readiness

Target: a validated Development artifact by October 11–12. Registration/Development closes October 12, 23:59 AoE (**October 13, 17:29 IST**); Final closes October 25, 23:59 AoE. Check the authenticated website for portal availability and dated amendments.

## Accounts and access

- [x] User reports website registration/team/captain/Track 1 prerequisites complete; authenticated pages have not been independently inspected.
- [x] Designated CodaBench account ready; Track 1 entry requested (user report, October 9).
- [x] Track 1 approval and visible Development upload area confirmed by user on October 9. Public overview/Submission Format inspected; authenticated account details remain unchecked.
- [ ] Team Number available; Team Key entered only in a trusted hidden prompt or secure local file.
- [ ] Authenticated Development competition link, remaining upload count and day boundary confirmed.
- [x] Public competition URL supplied and Submission Format inspected: https://www.codabench.org/competitions/17765/#/pages-tab. Organizer dispatch is manual; uploaded ZIPs are public.
- [x] Official House runtime injection/offline limits reviewed: evaluator supplies endpoint/model/per-unit token/proxies; local House access is not a documented packaging prerequisite. Authenticated participant notices still need checking.

## Agent and validation

- [x] Synthetic exact CLI `solve --task-dir /input --out /app/output` passes with a compatible local HTTP mock; exit 0 and exact declared toy deliverable. Genuine task correctness remains unverified.
- [ ] Genuinely use House to solve the current task; no prepared same-task answers, hidden assets, external models or runtime downloads.
- [x] Actual HTTP client uses injected endpoint/name/token, `/v1/chat/completions`, bearer auth and fixed sampling with no vendor-side tools; synthetic request assertions and loopback NO_PROXY test pass. Organizer proxy route remains untested.
- [x] Request accounting and bounded wall time implemented/tested; default eight requests, hard cap 25, output cap 4,000. Genuine admitted-request logs remain unavailable.
- [x] Build Linux/amd64; required `qfbench2.interface_version="2.0"` label; no `VOLUME`, including base-image inheritance. Verified in hosted image inspection; release image still pending.
- [ ] Dependencies and permitted artifacts baked in with recorded versions/licenses.
- [x] Unit suite passes: Windows 65 passed, 1 skipped, 86 subtests; Linux 66 passed, 86 subtests.
- [x] Public deterministic example verified with adapted host path bindings: 14 passed, 1 skipped. This does not establish Docker/full-gate or House-use compliance.
- [ ] Real House practice attempt completed and checked; mock results clearly labeled.
- [x] Synthetic restricted runtime verified on hosted Linux: non-root UID 65534, read-only root, `/tmp` 64 MiB/noexec, bounded processes/files, both output mounts; confinement/numerical/log/timeout probes pass. Organizer-host support remains unverified.
- [x] Output safety validation implemented/unit-tested; synthetic output has only its declared deliverable. Size/name/depth/link/special-file restrictions covered; this does not prove financial correctness.
- [ ] Public checker reward and pytest failures inspected; checker exit zero alone is insufficient.

## Image and descriptor

- [x] Participant code license selected by user: MIT, October 9. ChatGPT/Codex development assistance disclosed; third-party notice inventory still requires actual release review.
- [x] User approves prepared private GHCR build/test/push, October 9. Public visibility or organizer-confirmed confidential handoff remains separate.
- [x] Release and anonymous-pull workflows prepared; manual only, exact source/digest inputs, 25-minute caps, small one-day evidence. Release run 37833749802 passed all stages; anonymous-pull workflow remains undispatched.
- [x] Chosen root LICENSE added, Docker allowlist updated, `/opt/agent/LICENSE` copy/hash verified in the actual release image.
- [x] Actual offline inventory reviewed: 29 Python/97 Debian packages and retained notice paths, all nine participant file hashes match. This is metadata/notice-availability evidence, not a legal audit; dependency terms remain separate.
- [x] Image privately pushed and registry digest recorded in EXP-20261009-003; package API confirms private, tested/pushed image IDs match.
- [ ] If GHCR public route selected, explicitly approve exposed container source and irreversible public package visibility; repository may stay private.
- [ ] Actual image pushed and digest recorded; anonymous pull tested for public image, or exact mirror reference confirmed by organizers.
- [x] Portable Python 3.13.7 and `.venv313` provisioned; released toolkit v2.6.0 installed; contract version 1.1.0 and exemplar card verified.
- [ ] Full packaging compatibility validated with canonical fixture/parser; descriptor prepared only after actual license/team/image values exist.
- [x] Synthetic official packer works on Windows; local ZIP checker covers exact members, schema/parser, self-digest, claim byte binding and tamper cases. HMAC authentication remains organizer-only; no real participant ZIP created.
- [ ] Development descriptor uses `agenthon2026-coding-dev`, `coding`, `dev`, `api`, interface `2.0` and truthful five-field House disclosure.
- [ ] No fabricated image digest, team alias, license or extra descriptor keys.
- [ ] Derived alias obtained: `qfbench2 submission alias --team-number YOUR_NUMBER` (hidden Team Key prompt).
- [ ] Packed after the last descriptor/digest change: `qfbench2 submission pack --descriptor submission.json --team-number YOUR_NUMBER --out submission.zip`.
- [ ] ZIP contains toolkit-generated `submission.json` and `team-claim.json`; no Team Key, registry credentials or image layers. Uploaded ZIP/proof are public; proof is bound to this descriptor's bytes.

## Upload and verification

- [ ] User approves the concrete ZIP/image before upload.
- [ ] Correct designated account and Development portal used; submission ID and visible status recorded.
- [ ] Admissibility and evaluator feedback reviewed; official acceptance/score kept separate from local tests.
- [ ] Respect T1 limit: one Development upload/team/day, 23 total. Held/cancelled uploads count; platform `Failed` uploads do not. Local validation/packing consume none.
- [ ] Final portal/instructions checked before the one designated Final upload; no separate participant Verification upload assumed.

Official references: [submission guide](https://www.agenthon.net/guides/submission-format/), [Track CLI](https://github.com/Agenthon-2026/track1-coding-public/blob/main/SUBMISSION_CLI.md), [House model](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/HOUSE-MODEL.md), [runtime](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/DEVELOPMENT-RUNTIME.md), [team proof](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/starter-packs/track1/TEAM-CLAIM.md).

Linux validation: the user authorized the private repository/source push/checks. Authenticated included allowance and an existing $0 Actions budget with Stop usage Yes were verified before dispatch. Latest run `37827709463` succeeded at `9f9627d`, including actual HTTP/CLI integration with a local mock, computation/protection probes, evidence ownership and the pinned base. Six small evidence files were downloaded and verified locally. See `EXPERIMENTS.md` for outcomes. Synthetic/mocked checks do not establish real House task performance. Image publication and competition upload still require approval.
