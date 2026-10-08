# Learning notes and collaboration protocol

Our success criteria are both a valid competition submission and the ability to explain, rebuild, debug, and defend the solution. The protocol below persists throughout this project. These notes describe the source as inspected on October 8–9, 2026; update them when behavior changes.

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

## The current architecture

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
| `Dockerfile`, dependency locks | Package Python, libraries and agent source for Linux/amd64 so the evaluation runner does not install packages at task time. Exact dependency hashes improve repeatability. The base now pins the digest resolved by the verified builds; the published participant-image digest remains a later release step. |
| `.github/workflows/contract.yml` | Manually runs host-safe tests, builds the image and probes Linux confinement/numerical libraries with synthetic inputs and a mock model. It does not publish an image or submit to Agenthon. Hosted execution requires the cost/account check described in project status. |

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

## Study roadmap after the immediate blocker

1. Trace one complete mocked run and one real House task through the modules; draw the data, credentials and control-flow boundaries.
2. Rebuild the minimal client and repair loop independently, then explain timeout, retry and malformed-response handling.
3. Learn task-specific finance from observed tasks: units, compounding/day counts, no-arbitrage relationships and numerical tolerances.
4. Diagnose representative failures: ingestion/context, model reasoning, code execution, schema, finance method, numeric precision and infrastructure.
5. Study reproducible evaluation: paired comparisons, variance, confidence intervals, public-set overfitting and cost/success trade-offs.
6. Study sandbox mechanisms and portability using the verified GitHub Linux probes, then verify the organizer runtime when available. Keep deployment admissibility ahead of optional architectural complexity near the deadline.
