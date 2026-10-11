# Agenthon 2026 Track 1 agent

We are building a lightweight Python agent that uses the organizer's House model to solve previously unseen quant-finance coding tasks. Development deadline: **October 12, 2026, 23:59 AoE (October 13, 17:29 IST)**. Our target is a validated Development artifact by October 11–12.

**Submitted baseline:** source `8c23567`, MIT, public GHCR image and private source. [Release](https://github.com/sanchayata-nayal/agenthon-2026-track1/actions/runs/37833749802) and [anonymous pull](https://github.com/sanchayata-nayal/agenthon-2026-track1/actions/runs/37835983532) passed synthetic/interface checks. The real Team 709 ZIP passed local schema/byte-binding review and was uploaded as 970160. User reports score 0.0581; detailed model execution and task verdicts are unavailable. See [PROGRESS.md](PROGRESS.md) and [EXPERIMENTS.md](EXPERIMENTS.md) for exact provenance.

**October10 update:** user approved first upload; CodaBench created **970160** on October9 01:58IST. User reports score **0.0581**, leader **0.7674**, and program logs withheld. Current UI/results were not independently retrieved. Submitted source/digest above remains the baseline. Local candidate adds task-seed priority, explicit legacy input mapping, bounded sandbox inspection of data/templates, optional House inspection actions and offline Plotly; validation/release evidence is tracked separately. No score improvement is claimed until measured.

Candidate source **`923db91`** passed [no-publish Linux checks](https://github.com/sanchayata-nayal/agenthon-2026-track1/actions/runs/38071411004), the approved [release](https://github.com/sanchayata-nayal/agenthon-2026-track1/actions/runs/38072118037), and [anonymous pull](https://github.com/sanchayata-nayal/agenthon-2026-track1/actions/runs/38072466285). Linux tests: 110 passed, four host-tooling skips, 91 subtests. All 86 public input inspections completed with zero reader errors (208/226 files inspected, 18 bounded omissions). Tested, pushed and pulled image IDs match; source hashes match the approved commit. Its actual ZIP passed schema/byte-binding/body-match checks October 11/12. User reports 977195 Submitting and 975357 Cancelled; exact uploaded bytes and candidate score remain unverified. Resolve scheduling with organizers before another attempt.

## Contract and architecture

The container must accept `solve --task-dir /input --out /app/output`, read the task's `instruction.md` and supporting files, and write that task's requested deliverables. Filenames and formats vary. Official checks are sealed and run after the agent exits; the agent must not write reward files.

The candidate ingests bounded task context, inspects actual input structure inside the restricted Linux child, and asks House for complete Python. House may request a further read-only inspection when necessary. The parent returns bounded observations, then executes the solution and uses errors for repair. It uses no local model weights or third-party model APIs. Generated code must never run directly on the Windows host. Landlock ABI >=3 and seccomp are required; the runner fails closed if unavailable. Solution children are capped at 90 seconds and 2 GiB; trusted inspection at 20 seconds, House inspection at 30 seconds, and task staging at 42 MiB. These caps and incomplete library coverage can prevent some tasks from running.

| Module | Responsibility |
|---|---|
| `task.py` | Read instruction/card/inventory, exclude grader material, explain input mapping and stage permitted inputs. |
| `inspection.py` | Read bounded schemas/samples and longer templates; never import task Python. |
| `house.py` | Call only the injected House endpoint with fixed sampling parameters and counted requests. |
| `agent.py` | Coordinate inspection, generation, execution and repair within request/time budgets. |
| `execution.py` | Enforce the Linux child boundary, restricted paths, credentials, syscalls and resource limits. |
| `outputs.py` | Check deliverable safety, format basics and file-set agreement; financial correctness is separate. |

For example, a task may mention `/app/data` while the actual inventory contains `environment/data/stock_chars.pqt`. Context supplies the real mapping; trusted inspection supplies its Parquet columns and bounded rows. House uses those observations to generate code against `TASK_DIR`. A model inspection writes no deliverables and receives a disposable output directory. Completion requires an actual solve action and valid declared files. The task's computational seed takes priority; House's API sampling seed remains fixed independently. Plotly HTML embeds JavaScript for offline use.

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

Use that solve command inside the restricted Linux container with House variables supplied by the authorized runtime. Official offline runs provide no House service; the evaluator injects endpoint/model/per-unit token/proxy settings. Local House access is not a documented packaging prerequisite. Any mock used in tests verifies only interface behavior and is not a genuine House-model pass.

The official scoring/packaging toolkit requires **Python 3.13 or newer**; `.venv313` satisfies this. Its `CONTRACT_SET` reports `1.1.0`, and the exemplar task card validates. Public repositories are staged under `official/track1` (commit `3fa6e295601b18e0427502117a26ac4fcf32cdb2`) and `official/toolkit` (v2.6.0, commit `bd01548e34d21fd660d88fd06157078fb25ece4e`). They are practice and tooling resources, not contents to copy into the submission image.

Source structure: `src/agenthon_agent/` contains task ingestion, House client, execution restrictions, output validation, orchestration and CLI; `tests/` contains host-safe tests; `scripts/` contains task inspection, the adapted example check and a synthetic Linux contract probe; `Dockerfile` and pinned requirements define the planned image.

Docker installs the Linux/Python 3.13 dependency pins and hashes in `requirements-runtime.lock`. The Python 3.13.7 base pins the exact digest resolved by both initial successful builds. This base digest and a local image ID are distinct from the participant image's published registry digest. Local development package versions are recorded separately in `runs/development-dependencies.json`.

## First Linux verification

The manual GitHub Actions workflow `.github/workflows/contract.yml` builds Linux/amd64 and runs synthetic sandbox, numerical-library and mocked solve-loop probes. The user authorized the private [agenthon-2026-track1 repository](https://github.com/sanchayata-nayal/agenthon-2026-track1), source push and these checks. Before the first dispatch, authenticated billing showed 0/3,000 Actions minutes and 0/2 GB storage used, plus an existing $0 account Actions budget with Stop usage Yes; no billing settings changed. Those controls were independently verified on October 9. Before the October 10 candidate checks, the user reported 11/3,000 included minutes and $0 billed, then approved publication within the existing $0 cap; current controls were not separately retrieved. The first run exposed a CPython/seccomp startup incompatibility; the second exposed evidence-file ownership after computation passed; the third was fully green. [Run 37827709463](https://github.com/sanchayata-nayal/agenthon-2026-track1/actions/runs/37827709463) adds the actual HTTP client and entrypoint-equivalent CLI: one synthetic request, total 10, 0.5487 s. NO_PROXY loopback bypass and child credential isolation passed; organizer proxy routing and model reasoning are untested. The workflow does not publish an image, call House, or upload a competition submission.

Our explanations and execution-reporting protocol persist in `AGENTS.md`. [LEARNING_NOTES.md](LEARNING_NOTES.md) explains the architecture, important functions, repair flow, limitations and deeper-study topics so the implementation can be rebuilt and defended independently.

## Packaging and provenance

Build Linux/amd64 with all dependencies included, the required interface label, and no Docker `VOLUME`. Verify non-root execution, read-only root, 64 MiB `/tmp` with `noexec`, output limits, and both output mounts. The House model disclosure is:

```json
{"name":"nvidia/nemotron-3-super-120b-a12b","version":"rl-030326-fp8","revision":"rl-030326-fp8","training_cutoff":"unpublished","access":"api"}
```

Publish/push and upload only after the user's confirmation. A real image digest, derived team ID, and selected license are required before packaging. Use the official toolkit's hidden Team Key prompt; never put credentials in chat, source, the image, prompts, or the ZIP. [SUBMISSION_CHECKLIST.md](SUBMISSION_CHECKLIST.md) tracks readiness.

Participant code license: **MIT**, approved by the user on October 9 and included as `/opt/agent/LICENSE` in the container. The user separately approved private release, public container visibility and anonymous-pull checks. Competition upload still requires approval. ChatGPT/Codex assists development, code review and documentation; it is not a runtime model for the submitted agent. Third-party resources retain their licenses. Versions/notice paths are recorded; public task data/prepared answers are excluded from the image.

The registry is GHCR. Container storage/bandwidth is currently free; standard Actions jobs consume included minutes and must retain the verified $0 paid-overage stop. Package visibility is separate from repository visibility. A public package exposes the Python source inside the image, and GitHub documents that public package visibility cannot be reverted. Agenthon does not require a public code license merely to enter; our MIT selection was voluntary. The participant image is **public**, following explicit approval; repository remains private. The updated release workflow requires the explicitly approved expected package visibility and verifies it before and after pushing; it never changes that visibility.

[Private release run 37833749802](https://github.com/sanchayata-nayal/agenthon-2026-track1/actions/runs/37833749802) passed at `8c235673c1914a21adfdae4f86d32c31dcbe4c65`: 80 Linux tests passed, one intentional inventory-host skip, 86 subtests passed, all synthetic probes and exact participant-file hashes passed. The pushed image matches the tested local image; visibility was verified private at release and subsequently changed to public with approval. Recorded image reference:

```text
ghcr.io/sanchayata-nayal/agenthon-2026-track1@sha256:79781f85dadabaab2621c12fa475948d6bfbcff2761b3214787089765c2b43ee
```

Logs and 12 extracted release evidence files are saved in `runs/ci-37833749802/` (ignored). The inventory records 29 Python packages, 97 Debian packages, nine participant files and MIT notice hashes; actual libseccomp2 is `2.5.4-1+deb12u1`. Installed notice paths were found for every Python package and Debian copyright file. Image size is about 991 MiB uncompressed, not registry download size. Anonymous-pull run `37835983532` pulled this digest without login, matched its source/license/image ID and passed all three synthetic probes; job 31 s, seven evidence files saved in `runs/ci-37835983532/`. The validated ZIP was uploaded as submission 970160; the user reports score 0.0581. Detailed House execution and task verdicts are unavailable.

Release preparation is saved in `.github/workflows/release.yml`. It requires an explicitly approved full commit/SPDX license, expected visibility and root LICENSE, builds once, repeats the Linux probes, and inventories exact source/dependencies/notices before pushing. Its temporary workflow token is used only for the approved GHCR push; it never changes visibility. `.github/workflows/anonymous-pull.yml` then checks the approved digest from a fresh Docker credential directory, using the recorded source revision's probes. Both manual workflows have 25-minute caps and one-day small evidence; their actual successful execution is recorded in EXPERIMENTS.md. Public visibility was changed separately with approval.

The release inventory records Python distribution license headers/classifiers/notice paths, Debian package versions/copyright paths, the exact participant source/lock/license hashes and OS metadata. It reads installed files offline and does not determine legal compatibility. Review actual notices before public distribution; library notices retain their own terms. The base is digest-pinned and Python wheels are hash-locked. Debian `libseccomp2` is installed at build time without a version pin, so every release build is retested and its actual version recorded; rebuilding the same source is not promised to produce identical image bytes. The recorded registry digest identifies the image actually tested and pushed.

The current candidate's approved, anonymously verified reference is:

```text
ghcr.io/sanchayata-nayal/agenthon-2026-track1@sha256:2e2ce3a3986610ec14f8e8e299c70811a8f0cd0737d2f8f51acc8802c0c647a1
```

Its ten-field input body is `runs/dev-candidate-923db91/descriptor-body.json` (622 bytes, SHA256 `9d98e27f9a57327b130bcc371891b3df41d2e4d1c46db2a73b7010c84dbdc444`). Schema validation and independent audit passed; only the image digest changed from the baseline body. `scripts/prepare_descriptor.py` omits `team_id` and `descriptor_digest` because the official packer derives/seals them. This is not an uploadable descriptor yet. In a trusted interactive terminal, run these commands from the workspace:

```powershell
# Run from this workspace in a trusted interactive terminal; enter Team Key only at the hidden prompt.
.\.venv313\Scripts\python.exe -m qfbench2_common.cli submission pack --descriptor runs/dev-candidate-923db91/descriptor-body.json --team-number 709 --out runs/dev-candidate-923db91/submission.zip
.\.venv313\Scripts\python.exe scripts/check_submission_zip.py runs/dev-candidate-923db91/submission.zip --team-number 709
```

Enter the Team Key only in the packer's hidden prompt. Do not paste it into chat or use a key command-line argument. The module command above invokes the actual official CLI; its help succeeds. The portable `qfbench2.exe` launcher fails path canonicalization in this sandbox, so use the module form here. Pack leaves the input body unchanged and writes sealed bytes into the ZIP; the checker validates those bytes with both the official schema and contract parser, exact two-member layout, claim schema 2.0 and descriptor-byte hash. It cannot authenticate the HMAC without the key and does not prove registry access, model usage or official acceptance. The actual candidate ZIP passed October 11/12: 1,213 bytes, SHA256 `9ff3ffd20e1d6e7292bc0bce2c77198d5f8b0a740d2339cc7bb796a3c4652466`, correct Team 709/image and prepared-body match. These commands describe reproduction; no repacking is needed for the pending run. Our helper's three supported licenses are a tooling choice, not a claim about all competition-permitted licenses.

October 12 user-pasted portal text reports submission **977195 Submitting**, **975357 Cancelled**, daily **1/1** and total **3/23** used. No candidate score or exact uploaded-byte identity is established. Follow the [official submission guide](https://www.agenthon.net/guides/submission-format/): contact organizers about stuck uploads with IDs/status before another attempt. Key-free draft/evidence are saved under `runs/dev-candidate-923db91/`; no message has been sent. The refreshed [FAQ](https://www.agenthon.net/guides/faq/) says last Development runs start by October 12, 20:00 UTC (October 13, 01:30 IST), earlier than the general upload cutoff; request scheduling confirmation promptly.

The baseline artifact is `runs/dev-submission/submission.zip`, 1,213 bytes, SHA256 `9860e91c626f098263c0ecff306e83881a11fabaa62060e6a09f4a2cc5a353ee`. It references the original image digest `sha256:79781f85dadabaab2621c12fa475948d6bfbcff2761b3214787089765c2b43ee` and contains exactly `submission.json` and `team-claim.json` at root. Evidence is saved in ignored `runs/dev-submission/packaging-evidence.json`. Keep these bytes unchanged: they identify approved submission 970160. For a later candidate, use a new directory, tested published image digest and newly generated proof; obtain approval for that concrete upload and confirm an available daily attempt. A Submitted status alone proves receipt, not acceptance or a score.

The public [CodaBench Development page](https://www.codabench.org/competitions/17765/#/pages-tab) was inspected October 9. Uploads carry only the descriptor and team proof and await manual organizer dispatch. Its overview still mentions gVisor, whereas the current official Development runtime guide explicitly selects runc; organizer Landlock support is not established by our hosted test. Its older toolkit/schema example should not replace canonical installed validation. Authenticated remaining attempts/notices still need checking before upload.

## Official references

- [Track README](https://github.com/Agenthon-2026/track1-coding-public) and [CLI contract](https://github.com/Agenthon-2026/track1-coding-public/blob/main/SUBMISSION_CLI.md)
- [Rules](https://www.agenthon.net/rules/), [submission guide](https://www.agenthon.net/guides/submission-format/), and [licensing policy](https://www.agenthon.net/licensing/)
- [House contract](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/HOUSE-MODEL.md), [Development runtime](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/DEVELOPMENT-RUNTIME.md), and [toolkit](https://github.com/Agenthon-2026/Agenthon2026-public)

As reviewed October 8, the shared toolkit README recommends v2.6.0, the Track README v2.5.1, and the descriptor guide v2.4.4. This workspace uses released **v2.6.0**, with the frozen contract, exemplar card and real Team 709 ZIP validated locally. Organizer HMAC authentication and acceptance remain unverified. The canonical category vocabulary is `api`/`simulator`; the website's `byo-*` examples are stale, and this Track 1 entry uses `api`. Task cards and dated authenticated competition notices must be checked before submission.
