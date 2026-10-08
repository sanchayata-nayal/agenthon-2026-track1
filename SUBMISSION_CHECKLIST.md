# Submission readiness

Target: a validated Development artifact by October 11–12. Registration/Development closes October 12, 23:59 AoE (**October 13, 17:29 IST**); Final closes October 25, 23:59 AoE. Check the authenticated website for portal availability and dated amendments.

## Accounts and access

- [x] User reports website registration/team/captain/Track 1 prerequisites complete; authenticated pages have not been independently inspected.
- [ ] One designated CodaBench account chosen across all entered tracks; entry requested, terms accepted and approval confirmed.
- [ ] Team Number available; Team Key entered only in a trusted hidden prompt or secure local file.
- [ ] Authenticated Development competition link, remaining upload count and day boundary confirmed.
- [ ] Authorized House access/runtime instructions verified.

## Agent and validation

- [ ] Accept `solve --task-dir /input --out /app/output`; exit zero only after producing valid deliverables.
- [ ] Genuinely use House to solve the current task; no prepared same-task answers, hidden assets, external models or runtime downloads.
- [ ] Use injected endpoint/name/token/proxies; `/v1/chat/completions`, bearer auth, fixed sampling, no vendor-side tools.
- [ ] At most 25 admitted requests and 4,000 output tokens/request; count retries and bound wall time.
- [ ] Build Linux/amd64; required `qfbench2.interface_version="2.0"` label; no `VOLUME`, including base-image inheritance.
- [ ] Dependencies and permitted artifacts baked in with recorded versions/licenses.
- [x] Host-safe unit suite passes: 65 passed, 1 skipped, 86 subtests; Linux confinement still unverified.
- [x] Public deterministic example verified with adapted host path bindings: 14 passed, 1 skipped. This does not establish Docker/full-gate or House-use compliance.
- [ ] Real House practice attempt completed and checked; mock results clearly labeled.
- [ ] Restricted runtime verified: non-root UID 65534, read-only root, `/tmp` 64 MiB/noexec, bounded processes/files, both output mounts.
- [ ] Output contains task deliverables; no reward fabrication, work artifacts, links or special files; 64 MiB/file/tree, <=256 files, valid names/depth.
- [ ] Public checker reward and pytest failures inspected; checker exit zero alone is insufficient.

## Image and descriptor

- [ ] Participant code license selected by user (**currently TBD**); third-party notices/provenance recorded, including ChatGPT/Codex development assistance.
- [ ] User approves publication/push or organizer-confirmed confidential handoff.
- [ ] Actual image pushed and digest recorded; anonymous pull tested for public image, or exact mirror reference confirmed by organizers.
- [x] Portable Python 3.13.7 and `.venv313` provisioned; released toolkit v2.6.0 installed; contract version 1.1.0 and exemplar card verified.
- [ ] Full packaging compatibility validated with canonical fixture/parser; descriptor prepared only after actual license/team/image values exist.
- [ ] Development descriptor uses `agenthon2026-coding-dev`, `coding`, `dev`, `api`, interface `2.0` and truthful five-field House disclosure.
- [ ] No fabricated image digest, team alias, license or extra descriptor keys.
- [ ] Derived alias obtained: `qfbench2 submission alias --team-number YOUR_NUMBER` (hidden Team Key prompt).
- [ ] Packed after the last descriptor/digest change: `qfbench2 submission pack --descriptor submission.json --team-number YOUR_NUMBER --out submission.zip`.
- [ ] ZIP contains toolkit-generated `submission.json` and `team-claim.json`; no Team Key, registry credentials or image layers; proof kept private.

## Upload and verification

- [ ] User approves the concrete ZIP/image before upload.
- [ ] Correct designated account and Development portal used; submission ID and visible status recorded.
- [ ] Admissibility and evaluator feedback reviewed; official acceptance/score kept separate from local tests.
- [ ] Respect T1 limit: one Development upload/team/day, 23 total. Held/cancelled uploads count; platform `Failed` uploads do not. Local validation/packing consume none.
- [ ] Final portal/instructions checked before the one designated Final upload; no separate participant Verification upload assumed.

Official references: [submission guide](https://www.agenthon.net/guides/submission-format/), [Track CLI](https://github.com/Agenthon-2026/track1-coding-public/blob/main/SUBMISSION_CLI.md), [House model](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/HOUSE-MODEL.md), [runtime](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/DEVELOPMENT-RUNTIME.md), [team proof](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/starter-packs/track1/TEAM-CLAIM.md).

Linux next step: `.github/workflows/contract.yml` is prepared but not run. Confirm repository visibility, Actions minutes/cost and user approval before creating/publishing a repository or triggering it. Its synthetic/mocked checks do not establish real House task performance.
