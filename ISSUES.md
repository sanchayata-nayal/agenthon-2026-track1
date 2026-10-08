# Known issues

| ID | Issue | Impact | Next step |
|---|---|---|---|
| 1 | Genuine House behavior untested | Offline official runs provide no House service; evaluator injects endpoint/model/per-unit token/proxies | Test the real HTTP client against a clearly labelled local compatible mock. Local House access is not a documented packaging prerequisite; confirm authenticated notices and use genuine House in evaluator solves |
| 2 | Docker and WSL absent locally | Cannot run generated code safely on this Windows host | Hosted route operational: run 37824815270 succeeded at 8c61f44, including image, synthetic sandbox/numerical/mocked-loop and evidence archive. Windows refusal remains intentional |
| 3 | Python version mismatch resolved locally | Host default remains 3.12.2, but official toolkit needs >=3.13 | Use provisioned `.venv313` (portable Python 3.13.7); initial 3.12 environment is unused. For restricted-shell temp errors use workspace `runs/tmp` via `TEMP`/`TMP` |
| 4 | CodaBench entry blocker resolved by user report | Account ready, Track 1 approved and Development upload area visible on October 9 | Inspect authenticated portal details/remaining limits before real upload. No project upload has occurred; other account facts are self-reported |
| 5 | Code license and registry route undecided | Cannot finalize a truthful descriptor or publish an image | User selects license; confirm public/private-image preference before publication |
| 6 | Official version recommendations disagree | Local tools may drift from expected packaging behavior | v2.6.0 installed; contract version and exemplar card verified, complete packaging pending. Track README says v2.5.1; descriptor guide says v2.4.4 |
| 7 | Website schema prose retains `byo-*` values | Invalid category can consume/hold an upload | Use canonical schema/parser and `category: api`; do not add `house_endpoint_only` |
| 8 | Legacy task instructions sometimes reference `/app/...` inputs | Generic path handling may fail despite correct math | Inspect public task layout; design safe input path resolution under `/input` |
| 9 | Official checks unavailable to the running agent | Test-driven repair cannot rely on supplied pytest files in evaluation | Repair from execution diagnostics and task-derived validation; run public checks separately |
| 10 | Shared Development clock is 12 hours for the roster | Full card timeouts could leave many units unreached | Start with 360-second wall budget and measure latency/coverage |
| 11 | Organizer-host sandbox portability unverified; Landlock ABI >=3 required | Agent fails closed if the host kernel lacks support | Actual synthetic confinement/numerical/log/timeout probes passed on hosted Linux in run 37824406335 after narrow CPython/seccomp repair; confirm organizer support, not all hosts established |
| 12 | Initial child/task limits and dependency coverage | 2 GiB/90-second child caps, 42 MiB staging and missing specialized libraries can reject valid tasks | Measure public task failures after Linux/House access; add needed licensed dependencies within image/output limits |

Implementation has host-safe and actual Linux synthetic probe evidence plus an adapted organizer example check. Genuine House behavior and benchmark performance remain unverified. No issue is considered fixed beyond the evidence in EXPERIMENTS.md. CIM access failed; a Windows API fallback confirmed 15.6 GiB physical RAM and about 2.4 GiB available at inspection. The processor reports 20 logical CPUs (Intel family 6, model 154); an exact retail CPU name is unverified.
