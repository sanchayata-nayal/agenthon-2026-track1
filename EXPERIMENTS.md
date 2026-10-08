# Experiments and evidence

Use public practice tasks only. Keep interface checks, public checker results, real House runs, and official scores separate. A successful build or mock response is not a solved task.

New experiments use the detailed records below. The initial summary is historical evidence; fields not captured at the time must not be reconstructed as exact measurements.

| Date (IST) | Experiment | Evidence | Result |
|---|---|---|---|
| 2026-10-08 | Host/tool inspection | Python 3.12.2; Git 2.44.0; Docker/WSL not found; ~53.5 GiB disk free; 20 logical CPUs; CIM blocked, Windows API fallback confirms 15.6 GiB RAM / 2.4 GiB available at inspection | Development inventory only |
| 2026-10-08 | Official contract audit | Current public rules, Track README/CLI, House, runtime, image, descriptor and team-claim guides read | Contract understood; documentation discrepancies recorded |
| 2026-10-08 | Python/toolkit setup | Portable Python 3.13.7; `.venv313`; editable agent and official packages; toolkit v2.6.0 reports `CONTRACT_SET=1.1.0`; exemplar card validates | Setup verified; no submission proof generated |
| 2026-10-08 | Agent unit suite | `.venv313/Scripts/python.exe -m pytest tests -q --basetemp runs/pytest` | 65 passed, 1 skipped, 86 subtests; one symlink-creation test skipped on Windows; generated execution and House calls mocked |
| 2026-10-08 | CLI interface | `.venv313/Scripts/python.exe -m agenthon_agent.cli --help` | Help command succeeds; not a solve attempt |
| 2026-10-08 | Windows solve refusal | Exact solve CLI invoked on host | Exit 1 before model calls or generated execution, as intended |
| 2026-10-08 | Input and descriptor compatibility | All 86 public inputs ingested; official C5 coding Development fixture parsed with toolkit | Inspection/parser checks pass; no participant descriptor or submission created |
| 2026-10-08 | Runtime dependency lock | `uv pip compile` for Python 3.13/Linux x86_64 with hashes | Resolution succeeds; Docker installation/import behavior remains unverified |
| 2026-10-08 | Organizer deterministic interface example | `scripts/check_exemplar_local.py`; `runs/exemplar-interface/results.parquet`; unmodified organizer sources imported with host path bindings | 14 adapted public checks passed, 1 skipped (no bumped-spot rows); no House, Docker or full g0–g3 result |
| Pending | Mock end-to-end interface | Mock OpenAI-compatible response, restricted Linux execution | Not run; interface evidence only |
| Pending | First real House public-task attempt | Request count, runtime, deliverables, public checker output | Not run; House access unavailable |
| Pending | Docker platform contract | Prepared `.github/workflows/contract.yml` and `scripts/contract_probe.py`; synthetic sandbox and mocked solve loop | Not run; no repository published; Docker/Linux unavailable locally |
| Pending | Development upload | Submission ID, admissibility, official score | Not uploaded |

## Task result record

These results are local evidence, not an official score. Source pins: Track 1 `3fa6e295601b18e0427502117a26ac4fcf32cdb2`; toolkit v2.6.0 `bd01548e34d21fd660d88fd06157078fb25ece4e`.

For each attempt record task ID/category, agent version, prompt/configuration, House or mock mode, admitted request estimate, runtime, deliverables present, checker reward and failures, failure category, and likely cause. Record output/checker paths without copying tokens or untrusted task content into logs. Keep a fresh output directory for every attempt.

Only compare configurations on the same task selection and checker version. Change one substantial behavior at a time. Public task-specific expected values may be used for local grading, never as prepared answers in the solving agent.

## EXP-20261008-001 — Prepare a reproducible, bounded Linux contract run

- **Objective:** prepare hosted Linux validation without incurring paid GitHub usage; preserve a versioned source snapshot and explain every execution.
- **Source/config version:** initial participant source has no Git commit yet; exact commit will be recorded after initialization. Official Track 1: `3fa6e295601b18e0427502117a26ac4fcf32cdb2`; toolkit v2.6.0: `bd01548e34d21fd660d88fd06157078fb25ece4e`.
- **Mode/model:** setup and static review only; no inference, model parameters N/A. Planned CI uses mocked House responses and fixed synthetic probes, never a scored task answer.
- **Inputs:** `.github/workflows/contract.yml`, Dockerfile, hashed Linux/Python 3.13 runtime dependencies, current tests and synthetic sandbox probes.
- **Change from baseline:** preserve manual trigger and 25-minute standard Ubuntu job; add one concurrency group with replacement-run cancellation and one-day artifact retention. These settings reduce duplicate compute/storage but do not replace account billing controls.
- **Process/expected output:** verify GitHub access and included allowance; snapshot permitted source; create/push the authorized private repo; dispatch only after no-paid-usage conditions are verified. Expected CI evidence: unit suite, image platform/label/no-volume checks, filesystem/network/process restrictions, numerical imports/Parquet/JIT, timeout/log behavior and mocked solve loop.
- **Actual result:** static review complete; GitHub helper PowerShell syntax parses successfully. The official GitHub CLI 2.102.0 archive matched its published SHA256 before execution, and the existing Git Credential Manager login authenticated as `sanchayata-nayal`. Authenticated billing shows 0/3,000 Actions minutes used and 0/2 GB storage used; an existing account Actions budget is $0 with Stop usage Yes. No billing settings changed. Local Git initialized on main; no remote repository created, workflow dispatched or hosted minutes consumed by this work yet.
- **Errors/unexpected:** sandbox initially denied credential-account enumeration and Git index writes; approved escalations succeeded. Initial Git whitespace checking exposed CRLF text; `.gitattributes` now normalizes text to LF for Linux CI. Billing was verified after direct user sign-in.
- **Interpretation:** the workflow is prepared, not verified. No Linux, House, practice score or submission claim follows from static review.
- **Next action:** review the staged source snapshot, commit and perform the authorized private repository push and one bounded CI run. Record the exact SHA and hosted result as a separate experiment.

## EXP-20261008-002 — First Linux build and restricted runtime validation

- **Objective:** establish whether the participant image builds and its generate/execute/validate loop and numerical dependencies work under actual Linux confinement.
- **Source/config version:** `5e6686174fc013216d80619c888b2539d74b9f81`; manual `.github/workflows/contract.yml`, standard `ubuntu-24.04`, Python 3.13, 25-minute job limit, concurrency cancellation, one-day artifact retention. Runtime dependencies: `requirements-runtime.lock`. Official pins are unchanged from EXP-001.
- **Mode/model:** no real model or API credentials. The synthetic House client returns fixed toy-task code; sampling parameters N/A. Generated-code infrastructure is exercised inside the restricted container only.
- **Inputs:** current unit tests, Dockerfile, hash-locked runtime libraries, `scripts/contract_probe.py` and `agenthon_agent.execution --self-test`. Synthetic data/probes; no public benchmark answers shipped in the image.
- **Change from baseline:** first actual Linux execution of the existing implementation; no architecture or prompt change.
- **Process/expected output:** run unit tests, build Linux/amd64, inspect platform/label/no volumes, probe sandbox/mocked agent loop, then numerical imports/Parquet/JIT. Expected: successful image build and probe evidence, or a precise first failing layer. Dispatch uses the already-authorized private repository; unused included allowance and $0 Actions budget with Stop usage Yes were authenticated before execution.
- **Actual result:** [run 37823832032](https://github.com/sanchayata-nayal/agenthon-2026-track1/actions/runs/37823832032) failed at the first restricted child. Linux host tests: **66 passed, 86 subtests passed in 1.80 s**, no skips. Docker build and image platform/label/no-volume checks passed. Numerical probe skipped after the earlier failure. Exact logs saved to ignored `runs/ci-37823832032/workflow.log`; image inspection artifact downloaded under that run directory. Setup used Python 3.13.16; container is Python 3.13.7.
- **Errors/unexpected:** child exited 2 with `can't open file .../solution.py: [Errno 1] Operation not permitted`. Script code never began. CPython 3.13.7 `_Py_fopen_obj` calls `set_inheritable`, which tries `ioctl(FIOCLEX)` before `fcntl`; EPERM from our filter is fatal, whereas EACCES selects its documented-in-source fallback. Base resolved to `python:3.13.7-slim-bookworm@sha256:adafcc17694d715c905b4c7bebd96907a1fd5cf183395f0ebc4d3428bd22d92d`; the built local image ID is not a published registry digest.
- **Interpretation:** packaging/dependency installation works on this runner; sandbox compatibility does not yet work. Mocked Windows/Linux unit tests could not expose this real syscall interaction. No mock solve pass, numerical pass, House result or official score follows.
- **Next action:** return EACCES only for the denied FIOCLEX request to activate CPython's fcntl fallback, then repeat identical Linux probes. Other ioctl requests remain denied.

## EXP-20261008-003 — Repair CPython script startup under seccomp

- **Objective:** verify that CPython opens and executes the script using its safe fcntl fallback while keeping ioctl operations denied.
- **Source/config version:** `b7d9b5db571708fa0841310ab3b57e38c1b2692b`; parent `5e6686174fc013216d80619c888b2539d74b9f81` plus the single narrow rule in `execution.py`. Workflow, libraries and sandbox limits unchanged.
- **Mode/model:** synthetic code and mock House only; no inference or real credentials, model parameters N/A.
- **Inputs:** identical unit suite, image and restricted synthetic/numerical probes from EXP-002.
- **Change from baseline:** `ioctl` request FIOCLEX (0x5451) returns EACCES instead of default EPERM; it is still denied. The existing allowed fcntl close-on-exec path is unchanged. Sources: [CPython fileutils](https://raw.githubusercontent.com/python/cpython/v3.13.7/Python/fileutils.c), [Linux ioctl constants](https://raw.githubusercontent.com/torvalds/linux/v6.8/include/uapi/asm-generic/ioctls.h).
- **Process/expected output:** review and push the narrow change, manually rerun contract workflow within included allowance and existing $0 stop-usage budget. Expect the original script-open error to disappear and probes to proceed; remaining errors will identify subsequent compatibility issues.
- **Actual result:** [run 37824406335](https://github.com/sanchayata-nayal/agenthon-2026-track1/actions/runs/37824406335) passed all computation/protection stages: 66 unit tests + 86 subtests in 0.47 s; image build/contract; synthetic sandbox and mocked solve (toy total 10); all 11 numerical imports, NumPy/SciPy, pandas/Parquet round trip, Numba JIT, Polars; blocked input mutation, parent/private/proc/global-tmp access, socket/process creation, chmod/parent-limit/signaling; bounded logs and timeout cleanup. Numerical child exit 0, empty stderr. Logs: `runs/ci-37824406335/workflow.log` (ignored). Overall workflow conclusion failure because evidence archiving failed afterward.
- **Errors/unexpected:** upload-artifact could not read `runs/contract/results.json`: EACCES. Child files are private (umask 077) and owned by container UID 65534, while the uploader uses the host runner UID. Numerical outputs have the same ownership boundary.
- **Interpretation:** the narrow error-response repair resolved script startup and actual Linux probes passed on this runner. Archiving failed independently of computation. This still establishes neither genuine House reasoning nor a benchmark score, and does not prove organizer kernel support.
- **Next action:** after the containers exit, transfer ownership of the fixed synthetic evidence directories to the runner and repeat the workflow. Preserve the verified base digest for reproducibility.

## EXP-20261008-004 — Preserve readable CI evidence and the verified image base

- **Objective:** complete the evidence upload without weakening child runtime restrictions and confirm the exact verified base remains usable by digest.
- **Source/config version:** parent `b7d9b5db571708fa0841310ab3b57e38c1b2692b`; new workflow/Dockerfile revision SHA to be captured from the run. Same agent logic, numerical lock and container limits as EXP-003.
- **Mode/model:** synthetic tests and mock client; no real model, parameters N/A.
- **Inputs:** same probes, plus their output files for one-day artifact retention.
- **Change from baseline:** after container exit, the CI host changes ownership only in its two fixed synthetic evidence directories to the runner UID. Runtime umask/confinement unchanged. Docker base now pins the exact digest resolved by both earlier builds, rather than allowing its version tag to move; no intended base-content change.
- **Process/expected output:** run identical unit/build/runtime stages and archive the small JSON/Parquet/image-inspection artifacts successfully. Standard runner, 25-minute cap, included allowance and existing $0 stop-usage budget remain unchanged.
- **Actual result:** pending.
- **Errors/unexpected:** pending.
- **Interpretation:** the preceding run already passed computation; this run tests evidence preservation and digest enforcement.
- **Next action:** inspect the final status and download successful evidence before it expires.
