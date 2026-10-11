# Learning notes and collaboration protocol

Our success criteria are both a valid competition submission and the ability to explain, rebuild, debug, and defend the solution. The protocol below persists throughout this project. These notes preserve the submitted October 9 baseline and distinguish the October 10 improvement plans from verified implementation and experiments.

## How we work

Before every meaningful change or run, explain what we will do, why it is needed, where it fits in the agent, why the chosen approach is appropriate, and the expected result. Routine reversible work can proceed without repeated approval. Explain significant architecture, dependency, or experimental changes before implementing them.

For each meaningful execution, describe:

1. **Objective:** the specific claim we are testing.
2. **Inputs:** task/data, code revision, configuration, environment, and model or mock mode.
3. **Process:** the stages that will run and what each measures.
4. **Expected output:** the evidence that would support the claim.
5. **Actual output:** observed logs, artifacts, metrics, and errors.
6. **Interpretation:** what the evidence establishes and what it leaves unverified.
7. **Next step:** the highest-value follow-up and its reason.

For code changes, name the files and important functions, walk through critical logic, explain the behavior change, and identify the verification. Record meaningful experiments in `EXPERIMENTS.md`, including failures. Never record credentials or Team Keys. Defer deeper study to the topics below when the deadline requires focus; do not hide an unresolved assumption behind automation.

## The submitted baseline architecture

The LLM supplies proposed Python code. Ordinary Python orchestrates file handling, model requests, execution, and validation. A framework is unnecessary for this first loop: explicit functions make failure paths and budget consumption easy to inspect.

```text
CLI arguments
    ↓
Validate Linux runtime → ingest and stage permitted task inputs
    ↓
Build task context → ask House for JSON {code, deliverables}
    ↓
Parse response → execute code in a restricted child process
    ↓
Check exit status and basic deliverable safety
    ├── pass → return completion information on stderr
    └── fail → send bounded diagnostics to House → try a complete repair
                 (until the request or time budget runs out)

After the agent exits, the separate official checker judges correctness.
```

| File | Responsibility and important functions |
|---|---|
| `src/agenthon_agent/cli.py` | `main()` parses the `solve --task-dir ... --out ...` interface, calls orchestration, prints diagnostic JSON to stderr, and returns an exit code. Diagnostics must not become deliverable files. |
| `src/agenthon_agent/task.py` | `load_task()` reads instructions and inventories permitted files with size/path limits; `Task.context()` gives House instructions, filenames and bounded previews; `Task.stage()` copies allowed inputs into a private staging directory. Grader directories and control files are excluded. |
| `src/agenthon_agent/house.py` | `HouseClient.from_env()` requires injected endpoint, model alias and bearer credential. `complete()` sends one chat request, counts it conservatively, and rejects malformed or truncated responses. `_route_url()` validates the endpoint and forms the documented chat route. There is no external model fallback. |
| `src/agenthon_agent/agent.py` | `solve()` owns the clock and repair loop. `parse_solution()` validates JSON, safe relative deliverable names and Python syntax. `safe_diagnostic()` redacts secrets and bounds feedback. A completed run means execution and basic output checks passed; financial correctness remains unverified. |
| `src/agenthon_agent/execution.py` | `validate_runtime()` checks the required container/kernel support before model spending. `execute_python()` launches Python with a small environment, restricted filesystem/system calls, resource limits and a deadline. `_collect_output()` captures bounded stdout/stderr and cleans up on timeout. Infrastructure failures differ from script failures. |
| `src/agenthon_agent/outputs.py` | `validate_outputs()` enforces basic output safety: file count/size, regular files, safe names, no links or verifier reward files, and finite valid JSON. It does not know the required financial answer or fully validate every file format. |
| `Dockerfile`, dependency locks | Package Python, libraries and agent source for Linux/amd64 so the evaluation runner does not install packages at task time. Exact dependency hashes improve repeatability. The base pins its resolved digest; the participant image now has a separate published manifest digest verified by anonymous pull. |
| `.github/workflows/contract.yml` | Manually runs host-safe tests, builds the image and probes Linux confinement/numerical libraries, orchestration and the actual CLI/HTTP client using synthetic inputs. It does not publish an image or submit to Agenthon. Hosted execution requires the cost/account check described in project status. |

One important limit: text previews are context selection, not complete data ingestion by the model. Generated Python must inspect full staged files. This saves prompt space, but a misleading preview or truncated instructions can cause a wrong solution. We should improve this only after observing failures.

## A repair attempt, step by step

Suppose House returns code that reads a supplied CSV and writes `results.parquet`.

1. We parse the response before execution. Invalid JSON or Python syntax becomes a diagnostic rather than arbitrary shell execution.
2. The restricted child reads `TASK_DIR`, computes results, and writes `OUTPUT_DIR`. It receives no model credential or inherited proxy configuration.
3. A missing column may raise `KeyError`. The runner captures the traceback and exit code, with bounded output.
4. The orchestrator sends the task context, previous response and diagnostic to House. The model must return a complete replacement program.
5. The next attempt runs within the same overall task budget. Existing output is preserved, so repaired code must overwrite its deliverables and remove accidental extra files.
6. Even if the script exits successfully, output checks can reject missing, extra, unsafe, or malformed deliverables. A later official checker can still reject numerically wrong results.

This resembles **closed-loop control**: propose an action, observe the environment, then correct using feedback. It also resembles test-driven debugging. It is **not trained reinforcement learning**: we do not update model weights, fit a policy, or optimize a learned reward function. Inference-time feedback changes the next prompt; the House model remains fixed. The state is the task plus recent code/diagnostics, the action is a generated program, and the observations are execution/output checks.

## House use and budgets

The submitted agent must genuinely use House while solving each supplied task. Calling House during development, sending a decorative runtime request, or replaying a prepared benchmark answer does not establish this requirement. The implemented loop asks House to generate and repair the actual runtime solution. Official offline runs provide no House access; the evaluator injects the endpoint/model/per-unit token/proxies. Local House access is not a documented packaging prerequisite. A local compatible mock can test the actual HTTP client, but genuine model behavior remains unverified until an authorized House run occurs. See the [official runtime guide](https://github.com/Agenthon-2026/Agenthon2026-public/blob/main/docs/DEVELOPMENT-RUNTIME.md).

The current client sends `temperature=0`, `seed=42`, `n=1`, up to 4,000 output tokens and `enable_thinking=False`. It reads the actual runtime alias from `MODEL_NAME`; it does not guess a service model name. Fixed sampling reduces one source of variation but does not guarantee identical remote responses.

The published allowance recorded in our contract audit is at most 25 admitted requests per task. Our initial default is smaller: eight attempted requests and 360 seconds, capped by the task-card time limit with a finalization margin. Each model call and code execution also has an individual timeout, generally no more than 90 seconds in the loop. We count every attempted HTTP request because a lost/error response may already have been admitted by the organizer. There are no hidden automatic retries. The local count is a conservative estimate, not an authoritative organizer admission count.

Budgets make the policy explicit: additional repair can help a nearly correct program, but consumes time and calls that cannot be used elsewhere within the task. First collect failure evidence; then tune these limits. More iterations do not prove better task success.

## Why Docker and the additional sandbox both exist

An **image** is the packaged filesystem and launch configuration. A **container** is a running process environment created from that image. A successful image build proves packaging steps ran; it does not prove the container has the expected permissions or that its code solves a task.

Generated code is untrusted. We deliberately require several layers:

- **Outer runner:** Linux/amd64 container, UID 65534, read-only root, dropped capabilities, and a private 64 MiB `/tmp` tmpfs with `noexec`, `nosuid` and `nodev`. Mount options and runtime limits are supplied when starting a container; the Dockerfile alone cannot guarantee them.
- **Input staging and environment:** only selected inputs are copied; the generated child receives an explicit environment allowlist without House tokens or proxy secrets.
- **Landlock:** Linux kernel rules restrict which paths the child can read/write. The child can read staged inputs and installed libraries; it can write its output and private scratch. Parent-private files, global scratch and `/proc` are excluded.
- **seccomp:** Linux kernel filtering restricts system calls, including network creation, new processes and sensitive parent-process operations. Limited threading and required numerical-library operations are allowed.
- **Resource limits and cleanup:** memory, CPU time, file size and descriptors are bounded; a wall-clock deadline kills the process group. Logs are drained but only a bounded prefix is retained.

`noexec` prevents directly executing a binary from scratch; it does not stop an interpreter from reading Python source there. That is why it is one layer, not a complete sandbox.

The runner fails closed: Windows host execution is refused, and unsupported Linux security features abort before model spending. Landlock ABI >=3 and `libseccomp` are required. These restrictions can also block legitimate numerical-library behavior, so synthetic Linux probes must verify both allowed computations and forbidden operations. EXP-003 passed these probes on a GitHub Ubuntu runner after the startup repair below; Windows unit tests alone could not establish that. Organizer-kernel compatibility is still unverified. No software sandbox is a proof of complete isolation.

## How to interpret evidence

| Evidence | What it supports | What it cannot establish |
|---|---|---|
| Unit tests with mocks | Parsing, budgets, response handling, orchestration decisions and expected error paths | Real House behavior, Linux confinement or task correctness |
| Organizer deterministic example plus adapted public checks | The reviewed example's local interface/output behavior | Our agent's autonomous solving, House use or an official score |
| Docker build | Dependencies/source can be packaged by that builder | Runtime permissions, model access or a solved task |
| Synthetic Linux probe | Specific filesystem/network/process restrictions and numerical operations on that kernel | Every possible escape or correct finance answers |
| Synthetic HTTP/CLI integration | Real argument parsing, request serialization, compatible-response parsing and restricted execution through a loopback mock | House service access/inference, organizer proxy routing or benchmark correctness |
| Anonymous digest pull and repeated probes | The published image can be retrieved without registry login and passes those probes on the fresh runner | House solving, organizer-host support, a valid team proof or official acceptance |
| Real House public-task run plus public checker | End-to-end behavior and correctness on that public task/checker version | Hidden-task generalization or official leaderboard standing |
| Accepted Development run | Official admissibility and whatever score the organizer actually reports | A guarantee about a different image or Final evaluation |

**pass@1** concerns the first complete agent run per task, not necessarily the first model request. If permitted by the harness, internal generate/repair attempts belong to that one run and must share its resource/model budgets. Re-running a failed agent several times and choosing the best output is a different measurement. For a fixed public set, report successful tasks divided by all attempted tasks, with failures included and each task's first-run policy stated.

## Controlled improvements

An ablation changes one substantive feature while keeping task selection, checker version and budgets comparable. For example: compare initial generation only with generation plus error-driven repair on the same public task set. Record code/prompt versions, sampling parameters, request counts, elapsed time and failure categories for both. Report all results, not just wins.

Why this matters: apparent gains may come from easier tasks, more calls, a changed checker or random variation rather than the proposed feature. Public tasks are development data; repeated tuning on them can overfit prompts and heuristics. Use permitted data only, keep prepared answers out of the agent, and describe public results as development evidence rather than unseen-task guarantees.

## Case study: locating a Linux failure before changing the agent

The detailed evidence is in `EXPERIMENTS.md`, EXP-20261008-002 through 004. These runs use synthetic inputs and a fixed mock response. There is no House inference, benchmark task pass, or official score in this case study.

**EXP-002 — find the failing layer.** At source revision `5e66861`, the Linux unit suite passed **66 tests and 86 subtests**; the image built and its platform/label checks passed. The first restricted Python child exited **2**, reporting `EPERM` while opening `solution.py`. The script had not started. Numerical probes were skipped after this failure. This locates the problem between launching the interpreter and executing generated Python, before task reasoning or finance calculations.

A Python API is a programmer-facing function such as `open()`. A **system call** is a request to the operating-system kernel; one Python operation can cause several. Here CPython 3.13.7's `_Py_fopen_obj` also called `set_inheritable`, which tried `ioctl(FIOCLEX)` with request value `0x5451`. A file descriptor is a process's small numbered handle to an open file. **Close-on-exec** tells the kernel to close that handle when the process replaces itself with another program, preventing accidental handle inheritance. CPython normally has another route, `fcntl`, to set the same property.

Our default seccomp denial returned `EPERM` (“operation not permitted”), which made CPython abort. Returning `EACCES` (“permission denied”) for this specific denied request lets CPython choose its existing `fcntl` fallback. Both responses deny the ioctl; the error code determines the caller's next action.

**EXP-003 — change one cause and repeat.** Revision `b7d9b5d` changed only this narrow seccomp error response; it granted no ioctl operation and changed no prompt, dependency or budget. Repeating the same probes passed the 66 tests/86 subtests, sandbox and mocked solve loop (the toy result was **10**), all 11 numerical imports, Parquet round trip, Numba JIT, bounded logs and timeout cleanup. The tested forbidden file, network and process operations remained blocked. The numerical child exited **0** with empty stderr. The one-factor comparison supports the diagnosis that seccomp/CPython compatibility caused startup failure. A prompt rewrite could not repair an interpreter that had not begun executing the supplied program.

The overall workflow still failed at **artifact upload**: the host uploader received `EACCES` reading `results.json`. This was a different layer. The child ran as UID 65534 with `umask 077`, creating private files, while the uploader ran as the host runner's different user. Passing computations and failing evidence collection can coexist; an overall red CI status must be interpreted by stage.

**EXP-004 — preserve evidence after execution.** Revision `8c61f44` adds a host-side ownership handoff for the two fixed synthetic evidence directories **after containers exit**, while keeping child UID, umask and restrictions unchanged. It also pins the already-resolved base-image digest; the intended base content is unchanged. This separates runtime privacy from later access by the trusted evidence uploader. It does not give generated code broader access. Run `37824815270` passed every stage: the same computation/protection probes, 66 tests/86 subtests and successful evidence upload. The job took 71 seconds; its ZIP was 3,046 bytes. Downloaded artifacts were read back locally: the toy result is 10 and Parquet rows are `[1, 2]`. This final green status includes evidence collection, rather than hiding its earlier failure.

The engineering lesson is to classify failures by boundary: packaging → runtime startup → script execution → output checks → evidence collection. Use logs to choose the next hypothesis, change its smallest relevant cause, then repeat comparable inputs. These results establish the tested behavior on this GitHub runner. They do not establish genuine House solving, financial accuracy, organizer-kernel support or submission acceptance.

## Case study: test the actual HTTP client without claiming model capability

**Objective and reason.** EXP-20261009-001 closes a gap left by injecting a `MockHouse` object directly into `solve()`: that earlier test exercised orchestration but skipped real HTTP serialization, response parsing, environment configuration and successful CLI argument handling. The new probe keeps the production client and CLI unchanged while replacing the remote service with a small local HTTP server. It adds no agent dependency. The trusted probe is outside the submission image.

**Inputs and reconstruction.** Revision `9f9627d`, run `37827709463`, uses `scripts/http_cli_probe.py` under the same hardened Linux container. `/input` is mounted read-only and contains instructions to sum `data.json`, with values `[2, 3, 5]`. The only expected deliverable is `results.json` containing `{"total": 10}`. Reconstruct the run from the workflow's “Probe exact solve CLI and real HTTP client with loopback mock” step; it mounts probe tooling at `/checks`, output at `/app/output`, and evidence separately at `/evidence`.

The probe performs these stages:

1. Start a separate server process bound to `127.0.0.1` on an available port, and wait for its complete readiness record. A separate process keeps the CLI launcher single-threaded for its pre-execution sandbox setup.
2. Inject a synthetic model alias and bearer credential, plus that local endpoint. Configure an unusable proxy at `127.0.0.1:1`, with `NO_PROXY=127.0.0.1,localhost` in both uppercase and lowercase forms. The production client keeps urllib's environment handling; matching bypass settings allow this local connection.
3. Launch the real command as a subprocess:

   ```text
   python -m agenthon_agent.cli solve --task-dir /input --out /app/output
   ```

4. The real `HouseClient` sends `POST /v1/chat/completions`. The server checks bearer matching without logging the credential, JSON content type, task context, and the exact payload: model `synthetic-http-probe`, `max_tokens=4000`, `n=1`, `temperature=0`, `seed=42`, and `enable_thinking=false`. The server returns a compatible completion containing fixed toy Python code; it performs no inference.
5. The agent parses that response, executes the returned code under the child sandbox and validates its deliverable. The toy code asserts that no model or proxy environment variables reached the child. The probe checks exit status, stderr diagnostic, empty stdout, request count and exact output contents.

**Two boundaries matter.** Docker `--network=none` removes external connectivity but retains loopback inside the container, so the trusted CLI can contact this local fixture. The generated child additionally has network system calls denied by seccomp and receives no model credentials/proxies. Parent communication and child computation have different privileges. The successful proxy fixture supports this loopback bypass path; it does not verify a real organizer proxy or every non-exempt routing case.

Image inspection separately asserts user `65534:65534` and entrypoint `['python', '-m', 'agenthon_agent.cli']`. The probe wrapper overrides the Docker entrypoint to start its trusted fixture, then invokes that same module with the exact solve arguments. This checks entrypoint metadata and real CLI execution; it is not a claim that a genuine House service was reached through an untouched production launch.

**Actual result and interpretation.** The hosted run passed, including **66 unit tests and 86 subtests** and the existing Linux probes. The HTTP/CLI subprocess exited **0** in **0.5487 seconds**, sent one request, and the server received one. The sole deliverable was `{"total": 10}`; stdout was empty and stderr contained the completion diagnostic. The separate `http-cli.json` evidence explicitly records `synthetic_only: true` and `house_model: "not tested"`. It was archived under `runs/ci-37827709463/artifacts/contract-check-evidence/runs/http-evidence/`, alongside the separate output artifact and workflow log.

This establishes a working compatible transport and execution path with a deterministic fixture. Request parameters were verified, not used by a real model. The next evidence level is an authorized genuine House attempt, followed by public-task checking; there is still no House-solving pass, finance score or official acceptance from this experiment.

## How the release and team proof fit together

The release sequence is build → test that image → inspect source/dependency notices → push → record registry digest → approve public visibility → pull without credentials and test again → pack the descriptor/proof → approve upload. These are separate evidence levels. The initial private release passed in EXP-20261009-003; the user subsequently approved public package visibility, and anonymous pull passed in EXP-20261009-004. The published container is public while the GitHub source repository remains private. The real Team 709 ZIP passed local structural/byte-binding checks and was uploaded after explicit approval as submission **970160**. The October 10 score information below is user-reported and has not been independently verified in the portal.

`release.yml` builds exactly once because rebuilding between testing and pushing can produce different bytes, even from the same source. Python wheels are pinned with hashes and the base has a digest; the Debian package installation can still change. Record its actual versions, retest each release, and retain its registry digest. A local Docker image ID hashes the image configuration; the registry manifest digest identifies the pullable image manifest and layers. Use the pushed `RepoDigest` in the descriptor, never substitute the local ID or the base digest.

`image_inventory.py` reads installed metadata without importing scientific packages or using the network. It records notices/version information and hashes participant files; the workflow compares these against the checkout. An unexpected participant file aborts release. The inventory is evidence for review, not a legal judgment. A license notice must travel in the image. The user approved MIT, and its complete notice is copied to `/opt/agent/LICENSE`; the release confirmed its hash against the source. Dependency notices retain their own licenses. Agenthon's licensing policy does not require public licensing merely to enter; our MIT selection and the later public-visibility decision were separately approved choices.

Source repository visibility and package visibility are different. Keeping GitHub source private while making the container public still exposes `/opt/agent/src` to anyone who pulls it. GitHub documents public package visibility as irreversible. The initial push workflow checks private visibility and makes no visibility change. The later `anonymous-pull.yml` uses an empty Docker credential directory and never logs in; it pulls the recorded digest and checks its source/license labels, then runs that source revision's probes. This catches an image that works for its authenticated owner but cannot be pulled by organizers. Registry container storage/bandwidth is currently free; standard Actions jobs still consume included minutes, with our $0 paid-overage stop retained.

The submission has two different hashes. `descriptor_digest` covers the canonical descriptor object without that self-referential field. The claim's `descriptor_sha256` covers the **exact serialized bytes** stored as `submission.json`. Adding whitespace can leave the canonical object digest unchanged while breaking the claim binding; our tamper test checks this distinction.

`prepare_descriptor.py` writes only the ten non-secret preparation fields from an explicit real image reference and license choice: schema/interface version, competition ID, track, phase, category, image, image access, model disclosure and license. It omits `team_id` and `descriptor_digest`; the official `qfbench2 submission pack` command reads the Team Key in a hidden terminal prompt, derives the alias, seals the descriptor and writes `submission.json` plus `team-claim.json`. The user confirmed **Team Number 709** and holds the key locally. A number identifies the team; the key proves control of its registered identity, so it must never enter chat, command arguments or source. The claim contains an HMAC proof, not the key: a keyed authentication value that organizers can verify against registration. An existing conflicting alias is refused rather than overwritten, so copying the fixture's team alias is unsafe. The preparation body remains unchanged; inspect the sealed ZIP members, not the input body, for final validation. A ten-field preparation body alone is not an uploadable submission.

`check_submission_zip.py` checks bounded/exact members, duplicate fields, canonical schema and self-digest, Track 1 Development metadata, House disclosure, claim shape/team number and byte binding. It reads no key, so it cannot authenticate the HMAC or derive/check the real alias from credentials. Organizers do that against the registered key. The tool also cannot prove House usage or image availability. Its synthetic tests use a never-registered test key and digest; passing them validates the packaging mechanism only.

The public CodaBench overview mentions gVisor, while the freshly checked official Development runtime guide explicitly selects runc. Keep this discrepancy visible rather than pretending that our hosted runc result establishes organizer Landlock support or Final runtime behavior. No gVisor experiment has been run.

**Actual private release evidence.** Run `37833749802` built source `8c23567` once, tested it, inventoried it and pushed it privately, with all stages green. The Linux suite reported 80 passed, one intentionally skipped inventory-host test and 86 subtests. The synthetic HTTP call completed in 0.3558 seconds with one request and total 10; a deterministic local server's speed is not a House latency measurement. The inventory found 29 Python distributions and 97 Debian packages with installed notice paths; nine participant files matched their source/lock/license hashes. The job took 105 seconds, and the 13,732-byte evidence ZIP contains records rather than the roughly 991-MiB uncompressed image.

The pushed registry manifest digest is `sha256:79781f85dadabaab2621c12fa475948d6bfbcff2761b3214787089765c2b43ee`; its configuration image ID is different. The workflow compared the tested and pushed image IDs and recorded the registry reference separately. Both package visibility checks succeeded, and the after-push API reported private **at that release stage**. This historical result established private storage and tested-image identity; the later approved visibility change and separate anonymous run establish current public accessibility. Publication alone does not establish House use, financial correctness or an official score.

**Actual anonymous-pull evidence — EXP-20261009-004.** After the approved settings change, GitHub displayed that the package was public; the source repository API still reported private. Run `37835983532` used workflow revision `82dd6449d7550f2939cf00c6cdf29c9ee78ad00a`, but checked out the image's recorded source `8c235673c1914a21adfdae4f86d32c31dcbe4c65` for its probes. These two revisions have different responsibilities: the workflow defines verification steps, while the source label identifies the code packaged in the artifact. It pulled the exact existing registry digest from a fresh empty `DOCKER_CONFIG`, with no `docker login`. This prevents cached owner credentials from making a private image falsely appear anonymously accessible.

The pull, image contract/provenance checks and all three synthetic probes passed. The job took **31 seconds**, October 9 **01:28:53–01:29:24 IST** (October 8 19:58:53–19:59:24 UTC). There was **no rebuild and no unit-suite rerun**; the objective was to verify the already-built, published artifact from a fresh pull. Its HTTP mock completed in **0.531968376 seconds**, with one counted/received request, exit **0** and toy total **10**. The archived ZIP was **4,389 bytes**, containing seven evidence files; the uploader reported SHA256 `6e73696a685c56b9cb918c3f2f54ed14ef7fe51d899a4ad5c908670790ad213c`. Saved local evidence is under `runs/ci-37835983532/`.

This added accessibility evidence to the earlier build and runtime checks. It did not use a genuine House model or prove an official score, organizer-kernel support or a valid registered HMAC. The following steps were preparing the real ten-field descriptor body using this image and MIT, official hidden-prompt packing for Team 709, local structural/byte-binding checking, and the separately approved upload described below. The Team Key stayed with the user.

## Case study: the real Team 709 ZIP and approved upload

The user ran the official packer locally with the prepared descriptor body and **Team Number 709**, entering the Team Key through its hidden prompt. The resulting `runs/dev-submission/submission.zip` is **1,213 bytes**, with SHA256 **`9860e91c626f098263c0ecff306e83881a11fabaa62060e6a09f4a2cc5a353ee`**. `runs/dev-submission/packaging-evidence.json` records this artifact and the real anonymously tested registry reference. The root checker and independent audit passed: exactly `submission.json` and `team-claim.json`, correct team/image/Development metadata, official descriptor schema/self-digest, and claim binding to the exact descriptor bytes. The sealed descriptor matches the prepared body's intended fields.

This is stronger evidence than the earlier synthetic packaging tests: it checks the actual artifact intended for upload. It still does not authenticate the HMAC. **Byte binding** means the claim's SHA256 matches the precise descriptor file in this ZIP; it detects accidental edits or mismatched files. **HMAC authentication** means proving that the claim was made with the registered secret. Our read-only checker and independent audit do not read the Team Key, so they cannot establish that second claim. Organizers verify it against registration. Neither the Team Key nor the proof value belongs in these learning notes.

The approved upload used this exact ZIP. Repacking or modifying either member creates a different artifact and requires renewed checks. The ZIP is metadata and proof, not Docker layers: the organizer pulls the separately published image using its pinned registry digest. Passing local packaging checks consumes no competition attempt and establishes neither genuine House solving nor a finance score.

**Authenticated portal snapshot before upload, October 9.** After the user signed in, a read-only inspection confirmed the designated account `sanchayata-nayal`, an active Development phase, **0/1 daily attempts used** and **0/23 total attempts used**, with no submissions listed. These were the observed pre-upload counters, not current October 10 allowance claims.

**Approved upload and observed receipt.** The user then explicitly approved the concrete Development upload. Clicking the hidden file input initially failed to open a chooser, before selecting any file or consuming an attempt. The visible attachment button opened the chooser and the validated `submission.zip` was selected. CodaBench displayed submission **970160**, dated **October 9, 2026, 01:58 IST**, with status **Submitting** and no score at that observation. Counters became **1/1 daily** and **1/23 total** used. The receipt screenshot is saved at `runs/team709-submission-970160.jpg`. This proves an upload row was created; it does not by itself establish proof authentication, organizer dispatch, successful House execution or score.

The manual upload lifecycle remains relevant for any later candidate:

1. Use the confirmed designated CodaBench account and **Track 1 Development**. Check authenticated notices, the daily boundary and current attempt counters; the October 9 snapshots are historical.
2. Review a new concrete ZIP/image and obtain approval for that later upload. The approval already used for submission 970160 persists for that action, not an unspecified replacement. The portal makes uploaded ZIPs public; the key is absent and the included proof is bound to its descriptor.
3. Select the exact validated ZIP for the Development submission. Track 1 permits **one Development upload per team per day**, with 23 total; held/cancelled uploads count, while platform `Failed` uploads do not. Do not use another upload as a harmless interface test.
4. Record the submission ID, time and visible status. An upload marked submitted is waiting for **manual organizer dispatch**; it is not an evaluated or accepted solution yet.
5. Inspect eventual admissibility messages and evaluator results. Distinguish received ZIP, successful pull/authentication, agent execution, and official score. Use the actual failure evidence to choose any repair before spending a subsequent allowed attempt.

This preserves traceability from source revision → tested image digest → exact ZIP bytes → official submission ID. No further upload is performed by this documentation update.

## October 10: interpret the reported score and design reproducible improvements

**Reported outcome, with its evidence limit.** The user reports our score as **0.0581** and the leader's score as **0.7674** on October 10. These values have not been independently checked in the live portal. The user also reports that program logs are withheld and only scores are available. Treat the numbers as aggregate feedback; they do not identify which tasks failed, how many House requests were admitted, what exceptions occurred, or whether the main issue was computation, context, formatting or runtime. Do not infer a hidden traceback, exact failed-task count, or successful rule-compliance audit from this report alone.

Our submitted baseline remains source **`8c235673c1914a21adfdae4f86d32c31dcbe4c65`**, registry digest **`sha256:79781f85dadabaab2621c12fa475948d6bfbcff2761b3214787089765c2b43ee`**, ZIP SHA256 **`9860e91c626f098263c0ecff306e83881a11fabaa62060e6a09f4a2cc5a353ee`**, submission **970160**. Candidate `923db91` has now been tested and published under separate approval; it does not change this submitted baseline or its reported score.

**What the candidate implements, why, and how.** These changes address observable input-handling weaknesses rather than guessing withheld evaluator errors. Tests, release and anonymous-pull results in `EXPERIMENTS.md` determine what has been verified. They do not change the submitted baseline or establish a score gain.

| Candidate change | Reason and mechanism | Verification and limitation |
|---|---|---|
| Prioritize the task's requested numerical RNG seed | The baseline prompt says seed 42 universally, which can conflict with a task's simulation specification. Respect an explicit task seed and use 42 only as a fallback. This is separate from the House API sampling seed, which controls model generation. | Test conflicting-seed instructions and deterministic public simulations. A seed rule does not fix a wrong financial method. |
| Explain legacy input-path mapping explicitly | Some instructions mention `/app/...` while actual input files are staged elsewhere. Provide the real inventory-to-`TASK_DIR` relationship and require code to use that location; preserve directory structure and avoid arbitrary basename matches when names are ambiguous. | Check representative permitted public layouts and missing/ambiguous paths. Path correctness does not establish data semantics. |
| Inspect supplied data/schema before generation | A short text preview can hide CSV columns, Parquet schemas, shapes or missing values. Run trusted, bounded inspection code inside the existing restricted Linux runner and append useful observations to task context. This inspection needs no model request and introduces no new model provider or prepared solution. | Compare context on the same public inputs; measure bounded time/context overhead and inspect read/parse failures. Summaries can still omit information, and inspecting data is not solving finance. |
| Permit an optional House-authored inspection action before solving | For questions that need more input information, House may propose a small Python inspection program. Execute it under the same restrictions and return bounded stdout observations before requesting the final solution. This gives the model factual feedback instead of forcing a full solution from previews. | Exercise inspection → observation → solution and failure/timeout paths with labelled mocks, then measure real public-task behavior when available. It uses the existing House request/time budget and can leave fewer calls for solving; no additional model is introduced. |

Both trusted and model-authored inspection must use permitted staged inputs only. They cannot read grader assets, prepared answers, credentials or hidden tests. Model-authored code and its stdout remain untrusted; cap their size/time and retain normal secret redaction and sandbox boundaries. Inspection output belongs in context/evidence, not final task deliverables. These restrictions are part of the behavior to test, not an assumption that any Python inspector is safe.

`inspection.py` is an authored data reader, copied into the restricted child process. It reads task Python as text without importing it, summarizes CSV/JSON/Parquet/XLSX, and bounds expansion and output size. `agent.py` appends that observation to the initial House prompt. A House response can request `action: inspect` with code and no deliverables; the parent executes it in a disposable output directory, returns bounded observations, and asks for `action: solve`. Only a solve action that produces its declared files can complete the task. Both actions consume the existing request/time allowance.

This is an application of partial observability: the model chooses code using the information in its context, rather than the complete filesystem. An inspection is an information-gathering action. It can reduce uncertainty about column names and templates but costs time and, for House-authored inspection, a model request. We keep only three such observations and retain both the beginning and end of long diagnostic output.

Three public tasks mention Plotly. The candidate adds hash-locked Plotly and its Narwhals dependency while preserving existing dependency versions. Plotly builds interactive chart specifications in Python and can embed its JavaScript into a standalone HTML file. This supports offline HTML deliverables; browser-based image export is not introduced. A synthetic Linux export probe verifies compatibility with the existing confinement before release.

**Expected experiment, not a promised score gain.** Use the same permitted public task selection and checker version for baseline and candidate, record exact code/configuration changes, request counts, runtime, deliverables and checker results, and keep synthetic interfaces separate from House solving. First verify each change's failure path, then compare solving outcomes without selecting the best of repeated attempts. Explain whether gains came from better input information, fewer path/seed errors, more calls, or a different task mix. With only aggregate official feedback, these reproducible public experiments provide diagnosable evidence without claiming access to withheld logs or hidden tasks.

## October 10: connect the published candidate to a fresh ZIP

Approved source `923db912561a7d88586f13c660c2fa58e9291352` passed release 38072118037 and anonymous pull 38072466285. Its registry digest is `sha256:2e2ce3a3986610ec14f8e8e299c70811a8f0cd0737d2f8f51acc8802c0c647a1`. The tested, pushed and anonymously pulled image IDs match; all ten participant file hashes match the approved Git blobs. These comparisons connect source to the actual published bytes. The Linux suite passed 110 tests and 91 subtests, with four host-tooling skips. All 86 public input inspections completed with zero reader errors; this counts input inspections, not solved finance tasks.

The fresh input body is `runs/dev-candidate-923db91/descriptor-body.json`: 622 bytes, SHA256 `9d98e27f9a57327b130bcc371891b3df41d2e4d1c46db2a73b7010c84dbdc444`. Only its image field differs from the baseline body. The official packer must now seal a new descriptor and generate a new proof through the user's hidden local Team Key prompt. A changed image reference changes the descriptor bytes, so the old proof cannot bind to this candidate. Keep the original ZIP unchanged as the reproducible baseline.

Use the two candidate pack/check commands in README.md. Expected result: a new ZIP containing exactly `submission.json` and `team-claim.json`, then `zip_structure_and_byte_binding: passed`. This validates structure and byte binding; organizers authenticate the proof, run House and measure the score. Packing invokes no model or generated task code and launches no hosted job. A concrete validated ZIP and current attempt allowance must be reviewed before requesting its separate upload approval.

## October 12: separate packaging, queue status and scoring

The real candidate ZIP now passes local schema/Team 709 byte-binding/body-match checks. Its SHA256 is `9ff3ffd20e1d6e7292bc0bce2c77198d5f8b0a740d2339cc7bb796a3c4652466`; it remains unchanged since October 11. These checks establish that this local archive consistently names our tested image. They do not establish organizer authentication or that a particular uploaded record contains these same bytes.

The user-pasted portal table reports 977195 Submitting and 975357 Cancelled, with 1/1 daily and 3/23 total uploads used. A status is an observation of the platform workflow, not a finance correctness metric. We cannot distinguish queue waiting, intake review or an infrastructure hold from that text alone, and cancellation does not tell us its cause. Sending the same ZIP again would add another attempt without supplying diagnostic information.

The official submission guide directs stuck-upload questions to organizers with IDs/status before another attempt. A support draft is saved under `runs/dev-candidate-923db91/`; it is not sent. It asks whether the pending ID has passed intake and is scheduled before the FAQ's last-run-start cutoff, and asks why the other ID was cancelled. It contains no Team Key or proof. Preserve source/image/ZIP while requesting clarification so the pending score can be connected to a stable candidate. Record the organizer reply before changing code based on a suspected infrastructure problem.

## Study roadmap after the immediate blocker

1. Trace one complete mocked run and one real House task through the modules; draw the data, credentials and control-flow boundaries.
2. Rebuild the minimal client and repair loop independently, then explain timeout, retry and malformed-response handling.
3. Learn task-specific finance from observed tasks: units, compounding/day counts, no-arbitrage relationships and numerical tolerances.
4. Diagnose representative failures: ingestion/context, model reasoning, code execution, schema, finance method, numeric precision and infrastructure.
5. Study reproducible evaluation: paired comparisons, variance, confidence intervals, public-set overfitting and cost/success trade-offs.
6. Study sandbox mechanisms and portability using the verified GitHub Linux probes, then verify the organizer runtime when available. Keep deployment admissibility ahead of optional architectural complexity near the deadline.
