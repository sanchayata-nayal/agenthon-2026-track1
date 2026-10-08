# Known issues

| ID | Issue | Impact | Next step |
|---|---|---|---|
| 1 | House access not established | No genuine scored-model integration or autonomous practice pass possible | Check authenticated participant announcements and supported access; do not substitute external API credentials |
| 2 | Docker and WSL absent | Cannot run generated code safely or verify Linux/amd64 behavior on this host | Use prepared manual GitHub Actions checks after approval and minutes/cost/visibility checks; GitHub account exists but no repository yet |
| 3 | Python version mismatch resolved locally | Host default remains 3.12.2, but official toolkit needs >=3.13 | Use provisioned `.venv313` (portable Python 3.13.7); initial 3.12 environment is unused. For restricted-shell temp errors use workspace `runs/tmp` via `TEMP`/`TMP` |
| 4 | Designated CodaBench account not configured | Upload may be unavailable or held | Complete CodaBench account/entry steps. Other registration/team/track items are user-reported complete, not authenticated independently |
| 5 | Code license and registry route undecided | Cannot finalize a truthful descriptor or publish an image | User selects license; confirm public/private-image preference before publication |
| 6 | Official version recommendations disagree | Local tools may drift from expected packaging behavior | v2.6.0 installed; contract version and exemplar card verified, complete packaging pending. Track README says v2.5.1; descriptor guide says v2.4.4 |
| 7 | Website schema prose retains `byo-*` values | Invalid category can consume/hold an upload | Use canonical schema/parser and `category: api`; do not add `house_endpoint_only` |
| 8 | Legacy task instructions sometimes reference `/app/...` inputs | Generic path handling may fail despite correct math | Inspect public task layout; design safe input path resolution under `/input` |
| 9 | Official checks unavailable to the running agent | Test-driven repair cannot rely on supplied pytest files in evaluation | Repair from execution diagnostics and task-derived validation; run public checks separately |
| 10 | Shared Development clock is 12 hours for the roster | Full card timeouts could leave many units unreached | Start with 360-second wall budget and measure latency/coverage |
| 11 | Linux sandbox unverified; Landlock ABI >=3 required | Agent fails closed if the host kernel lacks support; Windows tests cannot prove confinement | Run trusted synthetic contract probe inside the restricted Docker runtime before real model code |
| 12 | Initial child/task limits and dependency coverage | 2 GiB/90-second child caps, 42 MiB staging and missing specialized libraries can reject valid tasks | Measure public task failures after Linux/House access; add needed licensed dependencies within image/output limits |

Implementation has initial host-safe test evidence and an adapted organizer example check, not a Linux/House verification. No issue is considered fixed beyond the evidence in EXPERIMENTS.md. CIM access failed; a Windows API fallback confirmed 15.6 GiB physical RAM and about 2.4 GiB available at inspection. The processor reports 20 logical CPUs (Intel family 6, model 154); an exact retail CPU name is unverified.
