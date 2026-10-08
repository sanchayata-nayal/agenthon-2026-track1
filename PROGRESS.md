# Progress

Last updated: October 9, 2026 (IST). Target: tested Development artifact by October 11–12; hard cutoff October 13, 17:29 IST.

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
- User reports website/team/track prerequisites complete; competition pages have not been independently inspected.
- User confirms designated CodaBench account ready, Track 1 entry approved and Development upload area visible (October 9). The earlier pending-approval blocker is resolved by that report; authenticated portal details and limits still need inspection before upload.
- Persisted the teaching/execution-reporting protocol in `AGENTS.md` and component explanations in `LEARNING_NOTES.md`.
- Verified existing GitHub authentication for `sanchayata-nayal`. Authenticated billing shows 0/3,000 Actions minutes used, 0/2 GB storage used, and an existing account Actions budget of $0 with Stop usage Yes. No billing settings changed. The user authorized a private repository, source push and bounded checks within the included allowance.
- Created and verified the private `sanchayata-nayal/agenthon-2026-track1` repository; pushed audited baseline `5e6686174fc013216d80619c888b2539d74b9f81` and subsequent recorded repairs.
- Hosted Linux image builds and platform/label/no-volume checks passed. After a narrow CPython/seccomp error-response repair, synthetic confinement, mocked solve, numerical-library/Parquet/JIT, bounded-log and timeout checks passed. Final run `37824815270` succeeded at `8c61f44221f441d95ee9dd9ba93be096a2a97376`, including the verified base digest and evidence ownership/archive step. Downloaded four small evidence files and logs; trusted local JSON/Parquet readback passed.

## Pending

- Inspect authenticated Development portal details/remaining limits before submission. User reports approval and visible upload area; no upload has been made by this project.
- Exercise the real HTTP client against a labelled local compatible mock. Official offline runs offer no House service; evaluator injection is documented, and local House access is not a packaging prerequisite. Genuine model behavior remains untested; confirm authenticated participant notices. Credentials must stay outside chat and source control.
- Keep exact tested revision/evidence linked in experiment records; included allowance, paid-overage blocking and private visibility were verified before dispatch. No more reruns are needed for documentation-only updates.
- Confirm organizer-host Landlock ABI >=3/support. The hosted runner passed the actual synthetic restrictions and numerical probes, which does not establish every host or adversarial case.
- Complete compatibility/packaging validation of toolkit v2.6.0 and broader task-library coverage.
- Run the exact CLI with the real HTTP client against a compatible mock server, then a genuine House task when authorized runtime access is available; keep public checker and official-score evidence separate.
- Choose participant code license and registry/private-image route.
- Produce a real image digest and toolkit-generated ZIP; obtain approval before publishing or uploading.
- Confirm Development upload status and evaluator feedback; prepare the one designated Final artifact later.

## Session state

**Completed:** first agent, Python 3.13 setup, private repository, verified cost controls, Linux image build and synthetic sandbox/numerical/mocked-loop probes; traceable failures and repairs.

**Current state:** Linux synthetic execution and the adapted organizer example checks pass. Real HTTP/CLI integration and genuine House reasoning remain unverified; Windows generated-code execution is refused. No full g0–g3 result, published participant image/digest, submission ZIP, upload or official score exists.

**Next action:** test the exact CLI and real House HTTP client with a clearly labelled local compatible mock; complete designated CodaBench setup alongside it.

**Deadline risk:** organizer-kernel portability, actual HTTP integration and image/descriptor preparation still need resolution. CodaBench approval/upload access is now confirmed by the user. Genuine House behavior remains untested; offline access is not documented as a packaging prerequisite. Task-library gaps and the one-upload-per-day limit reduce recovery time. Avoid late architectural changes.
