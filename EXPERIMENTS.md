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
