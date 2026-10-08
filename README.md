# Agenthon 2026 Track 1 agent

We are building a lightweight Python agent that uses the organizer's House model to solve previously unseen quant-finance coding tasks. Development deadline: **October 12, 2026, 23:59 AoE (October 13, 17:29 IST)**. Our target is a validated Development artifact by October 11–12.

**Status:** the first agent and host-safe tests are implemented. Tests passed (65 passed, 1 skipped; 86 subtests). The organizer's deterministic exemplar produced `results.parquet` and passed 14 adapted local public checks, with one skipped check. No House-model task pass, Docker contract pass, accepted upload, or official score has been established. See [PROGRESS.md](PROGRESS.md) and [EXPERIMENTS.md](EXPERIMENTS.md) for evidence.

## Contract and architecture

The container must accept `solve --task-dir /input --out /app/output`, read the task's `instruction.md` and supporting files, and write that task's requested deliverables. Filenames and formats vary. Official checks are sealed and run after the agent exits; the agent must not write reward files.

The implementation ingests bounded task context, asks the House model for Python, executes it in a restricted Linux container, and uses execution diagnostics for repairs. It uses no local model weights or third-party model APIs. Generated code must never run directly on the Windows host. The runner requires Linux container isolation with Landlock/seccomp restrictions and fails closed when those restrictions are unavailable. Its Linux behavior is not yet verified: Landlock ABI >=3 is required on the host kernel. Child execution is capped at 90 seconds and 2 GiB; task staging is capped at 42 MiB. These initial safety limits and incomplete library coverage may prevent some tasks from running.

The client reads `MODEL_ENDPOINT`, `MODEL_NAME`, `MODEL_TOKEN`, and the organizer's proxy settings. Calls use `POST $MODEL_ENDPOINT/v1/chat/completions` with bearer authentication. The default agent budget is eight requests and 360 seconds, capped by the task card. The organizer permits at most 25 admitted requests and 4,000 output tokens per request; retries and admitted failures spend requests. Fixed sampling settings and a smaller local budget leave room for failures within the shared Development clock.

## Local development

Current host inspection found Windows, Python 3.12.2, Git 2.44.0, and approximately 53.5 GiB free disk space. Docker and WSL were not found. CIM queries were blocked; a Windows API fallback confirmed 15.6 GiB physical RAM, about 2.4 GiB available during inspection, and 20 logical CPUs. No GPU is required for our orchestration.

Portable Python 3.13.7 is provisioned under `.python`, and `.venv313` contains the editable agent and official packages. The earlier Python 3.12 environment is unused. Run host-safe tests and inspection from the workspace root:

```powershell
.\.venv313\Scripts\python.exe -m pytest tests -q --basetemp runs/pytest
.\.venv313\Scripts\python.exe scripts/inspect_task.py --task-dir official/track1/units/t1-EXAMPLE-bs-greeks-pde
.\.venv313\Scripts\python.exe -m agenthon_agent.cli --help
```

The reviewed organizer example can be rerun into a **fresh** directory with `.\.venv313\Scripts\python.exe scripts/check_exemplar_local.py --out runs/exemplar-interface-new`. This imports the unmodified example/checker with host path bindings. It executes no generated model code and does not exercise Docker, the full admissibility gates, or House use. The existing output is at `runs/exemplar-interface/results.parquet`.

If the portable interpreter encounters restricted-shell temporary-directory errors, create `runs/tmp` and point `TEMP` and `TMP` there for the current terminal. The interpreter and package installation were verified with workspace temporary storage; those errors must not be confused with agent test failures.

The CLI shape is:

```text
python -m agenthon_agent.cli solve --task-dir /input --out /app/output
```

Use that solve command inside the restricted Linux container with House variables supplied by the authorized runtime. Missing House access is a blocker to scored behavior. Any mock used in tests verifies only interface behavior and is not a House-model integration pass.

The official scoring/packaging toolkit requires **Python 3.13 or newer**; `.venv313` satisfies this. Its `CONTRACT_SET` reports `1.1.0`, and the exemplar task card validates. Public repositories are staged under `official/track1` (commit `3fa6e295601b18e0427502117a26ac4fcf32cdb2`) and `official/toolkit` (v2.6.0, commit `bd01548e34d21fd660d88fd06157078fb25ece4e`). They are practice and tooling resources, not contents to copy into the submission image.

Source structure: `src/agenthon_agent/` contains task ingestion, House client, execution restrictions, output validation, orchestration and CLI; `tests/` contains host-safe tests; `scripts/` contains task inspection, the adapted example check and a synthetic Linux contract probe; `Dockerfile` and pinned requirements define the planned image.

Docker installs the Linux/Python 3.13 dependency pins and hashes in `requirements-runtime.lock`. The base tag is versioned; pin its digest after the first successful build. Local development package versions are recorded separately in `runs/development-dependencies.json`.

## First Linux verification

The recommended next route for this laptop is the prepared manual GitHub Actions workflow `.github/workflows/contract.yml`. It builds Linux/amd64 and runs `scripts/contract_probe.py` to check sandbox behavior and the solve loop with a mock model. It has **not run**. The user has a GitHub account but no project repository yet. Confirm repository visibility, account permissions and available Actions minutes/cost before uploading or triggering it. Publication and external runs require the user's confirmation. The workflow does not publish an image, call House, or upload a competition submission.

## Packaging and provenance

Build Linux/amd64 with all dependencies included, the required interface label, and no Docker `VOLUME`. Verify non-root execution, read-only root, 64 MiB `/tmp` with `noexec`, output limits, and both output mounts. The House model disclosure is:

```json
{"name":"nvidia/nemotron-3-super-120b-a12b","version":"rl-030326-fp8","revision":"rl-030326-fp8","training_cutoff":"unpublished","access":"api"}
```

Publish/push and upload only after the user's confirmation. A real image digest, derived team ID, and selected license are required before packaging. Use the official toolkit's hidden Team Key prompt; never put credentials in chat, source, the image, prompts, or the ZIP. [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) tracks readiness.

Participant code license: **TBD; user selection pending**. ChatGPT/Codex is assisting development, code review, and documentation; it is not a runtime model for the submitted agent. Third-party resources retain their licenses. Record pinned library versions and notices before image release; do not bundle public task data or prepared task answers.

## Official references

- [Track README](https://github.com/Agenthon-2026/track1-coding-public) and [CLI contract](https://github.com/Agenthon-2026/track1-coding-public/blob/main/SUBMISSION_CLI.md)
- [Rules](https://www.agenthon.net/rules/), [submission guide](https://www.agenthon.net/guides/submission-format/), and [licensing policy](https://www.agenthon.net/licensing/)
- [House contract](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/HOUSE-MODEL.md), [Development runtime](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/DEVELOPMENT-RUNTIME.md), and [toolkit](https://github.com/Agenthon-2026/Agenthon2026-public)

As reviewed October 8, the shared toolkit README recommends v2.6.0, the Track README v2.5.1, and the descriptor guide v2.4.4. This workspace uses released **v2.6.0**, with the frozen contract version and exemplar card validated; complete packaging validation remains pending. The canonical category vocabulary is `api`/`simulator`; the website's `byo-*` examples are stale. Task cards and dated authenticated competition notices must be checked before submission.
