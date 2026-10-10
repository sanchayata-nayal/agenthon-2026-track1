# Progress

Last updated: October 10, 2026 (IST). First Development upload created October 9; hard cutoff October 13, 17:29 IST. Current priority: improve the measured baseline.

## Completed

- Read the current official rules, Track README/CLI, House guide, packaging, licensing, and Development runtime documentation.
- Confirmed local filesystem and terminal access; inspected Windows tools and free disk space.
- Located Python 3.12.2 and Git 2.44.0; Docker and WSL were not found. Windows API fallback confirms 15.6 GiB RAM and about 2.4 GiB available at inspection; hosted Linux is preferred.
- Downloaded official Track 1 commit `3fa6e295601b18e0427502117a26ac4fcf32cdb2` and toolkit v2.6.0 commit `bd01548e34d21fd660d88fd06157078fb25ece4e`.
- Provisioned portable Python 3.13.7 and `.venv313`; installed the editable agent and official packages. Toolkit `CONTRACT_SET` is `1.1.0`; exemplar card validates.
- Official coding Development descriptor fixture accepted by the toolkit parser. No participant descriptor or proof has been fabricated.
- Inspected all 86 public task inputs successfully; generated a Linux/Python 3.13 runtime dependency hash lock.
- Chosen a small Python generate/execute/repair loop with bounded House use and container-only generated-code execution.
- Implemented the House client, agent loop, task/output handling, fail-closed execution restrictions, CLI and tests; prepared Docker and manual GitHub Actions contract checks.
- Windows host-safe suite: 65 passed, 1 skipped, 86 subtests; CLI help works. Linux suite: 66 passed, 86 subtests; the symlink test runs on Linux.
- Ran the organizer deterministic exemplar through `scripts/check_exemplar_local.py`: `runs/exemplar-interface/results.parquet` produced; 14 adapted public checks passed, one skipped because bumped-spot rows are absent. This is neither a House-agent pass nor Docker/full-gate verification.
- User reports website/team/track prerequisites complete; the public Development overview and Submission Format were independently inspected October 9. Authenticated account limits/notices remain unchecked.
- User confirms designated CodaBench account ready, Track 1 entry approved and Development upload area visible (October 9). The earlier pending-approval blocker is resolved by that report; authenticated portal details and limits still need inspection before upload.
- Persisted the teaching/execution-reporting protocol in `AGENTS.md` and component explanations in `LEARNING_NOTES.md`.
- Verified existing GitHub authentication for `sanchayata-nayal`. Authenticated billing shows 0/3,000 Actions minutes used, 0/2 GB storage used, and an existing account Actions budget of $0 with Stop usage Yes. No billing settings changed. The user authorized a private repository, source push and bounded checks within the included allowance.
- Created and verified the private `sanchayata-nayal/agenthon-2026-track1` repository; pushed audited baseline `5e6686174fc013216d80619c888b2539d74b9f81` and subsequent recorded repairs.
- Hosted Linux image builds and platform/label/no-volume checks passed. After a narrow CPython/seccomp error-response repair, synthetic confinement, mocked solve, numerical-library/Parquet/JIT, bounded-log and timeout checks passed. Final run `37824815270` succeeded at `8c61f44221f441d95ee9dd9ba93be096a2a97376`, including the verified base digest and evidence ownership/archive step. Downloaded four small evidence files and logs; trusted local JSON/Parquet readback passed.
- Exact solve CLI and real HTTP client passed against a clearly labelled loopback mock in run `37827709463` at `9f9627dbbb6a702492fd9cdd2f4b796ca076e2b0`: one request, exit 0, total 10, 0.5487 s, NO_PROXY bypass and absent child secrets. Six evidence files and logs saved; trusted JSON/Parquet readback and hashes passed. No genuine inference occurred.
- Prepared manual release/private-push and credential-free pull workflows, bounded offline image inventory, descriptor-body helper and read-only ZIP checker. Synthetic official Windows packing and tamper checks pass. Latest host suite: 79 passed, 2 skipped, 86 subtests; both skips are Windows link-creation restrictions. Release execution is recorded below; anonymous-pull workflow remains undispatched.
- User approved MIT and the prepared private GHCR release on October 9. Added the complete participant notice, Docker allowlist entry, image license label and `/opt/agent/LICENSE` copy. Public visibility and CodaBench upload remain separate approvals.
- Private release run `37833749802` at `8c235673c1914a21adfdae4f86d32c31dcbe4c65` passed all stages: Linux 80 passed/1 intentional skip/86 subtests, build, three synthetic probes, offline inventory/source hash comparison and private push. Registry digest `sha256:79781f85dadabaab2621c12fa475948d6bfbcff2761b3214787089765c2b43ee`; API confirms private. Twelve evidence files, logs and metadata saved; trusted local readback/hash manifest passed. Inventory records 29 Python/97 Debian packages and 9 participant files with MIT included.
- User approved public container visibility and anonymous-pull checks October 9. GitHub setting confirms public; source repository API remains private. Run `37835983532` passed credential-free digest pull and all three synthetic probes without rebuild; seven evidence files/logs/metadata saved and verified locally. Job 31 s. User confirmed Team Number 709 and local Team Key access. The real ten-field descriptor input is prepared at `runs/dev-submission/descriptor-body.json`.
- User ran the official hidden-prompt packer and checker for Team 709. Root checker rerun and independent read-only audit passed for the real 1,213-byte ZIP: exact two root members, canonical schema/parser, self-digest, claim schema 2.0, correct team and descriptor-byte binding. It matches the prepared body and anonymously tested image. ZIP SHA256 `9860e91c626f098263c0ecff306e83881a11fabaa62060e6a09f4a2cc5a353ee`; evidence saved. Root did not read or enter the Team Key.
- User approved the concrete first ZIP upload; authenticated page confirmed designated account and unused allowance. CodaBench created **970160**, October 9 01:58 IST, initially Submitting/no score; receipt screenshot saved. One daily and one total attempt used at that snapshot. October 10 user reports **0.0581** and leader **0.7674**; current score UI not independently verified. User confirms program logs withheld, only scores available.
- Audited all 86 permitted public input interfaces: 40 legacy input paths, 20 seed mentions, six long Python templates, three Plotly mentions; no staging/inventory cap failure. Candidate input-observation/protocol/seed/path/dependency improvements are being validated separately from the submitted image.
- Candidate source `923db912561a7d88586f13c660c2fa58e9291352` privately committed/pushed. Host suite 111 passed/3 skips/91 subtests. No-publish Linux run `38071411004` passed every stage: 110 passed/4 host-tooling skips/91 subtests, image contract, confinement/numerical/JIT/offline Plotly/HTTP probes, all 86 public input inspections. Inspection 208/226 files, 18 bounded omissions across three tasks, zero reader errors, 16.5371 s. Seven evidence files/logs saved and trusted readback/hash manifest passed. No candidate registry digest or score yet.

## Pending

- Recheck authenticated allowance before any next separately approved upload. The first upload exists; root cannot inspect Chrome this turn due browser URL verification failure.
- Genuine model behavior remains untested. Official offline runs offer no House service; evaluator injection is documented, and local House access is not a packaging prerequisite. Confirm authenticated participant notices; keep credentials outside chat and source control.
- Keep exact tested revision/evidence linked in experiment records; included allowance, paid-overage blocking and private visibility were verified before dispatch. No more reruns are needed for documentation-only updates.
- Confirm organizer-host Landlock ABI >=3/support. The hosted runner passed the actual synthetic restrictions and numerical probes, which does not establish every host or adversarial case.
- Broaden task-library coverage using actual task outcomes; local toolkit v2.6.0 packaging validation now passes for the real ZIP.
- Run a genuine House task when authorized runtime access is available; keep public checker and official-score evidence separate from synthetic HTTP success.
- Candidate host and Linux checks are complete. User reports 11/3,000 included Actions minutes and $0 billed before this run; existing $0 stop controls were verified earlier. Current token cannot read billing usage; no scope expansion or paid settings change occurred.
- Preserve the submitted baseline; publish/package/upload a tested candidate only with concrete approval. Genuine House-score improvement remains unmeasured. Prepare the one designated Final artifact later.

## Session state

**Completed:** preserved the first submitted baseline/score report; implemented input/schema/template observation, optional House inspection, task-seed priority, path guidance and offline Plotly. Candidate host/Linux checks passed and evidence/experiment records are saved.

**Current state:** first upload 970160 exists, user-reported score 0.0581. Its image remains unchanged/public. Candidate source `923db91` passes actual Linux build/contract/library/input checks. It is not published or scored. Program logs are withheld per user; specific baseline failures are unknown. Synthetic/interface checks do not establish a candidate score gain.

**Next action:** obtain approval to release tested source `923db91` to the existing public package and verify anonymous pull, then prepare a new Team 709 ZIP. A later upload requires concrete approval/current attempt review.

**Deadline risk:** no local genuine House service and withheld logs limit diagnosis; the candidate's mathematical correctness and score remain unmeasured. Hosted confinement does not prove organizer-kernel portability. Daily upload limits and manual dispatch reduce iteration time before October 13 17:29 IST. The first reported score provides a baseline; a next approved scored candidate is the highest-priority measurement.
