# Issue #87 independent Tester acceptance

**Verdict — PARTIAL.** The exact revised candidate reconstructed cleanly. The offline contract, both published evidence packages and independent RAW rejection controls passed. The isolated receiver simulation passed its decision and recovery cases. Live trusted receiving and recovery in a fresh agent session remain unchecked. The live coverage gap prevents a full acceptance or activation recommendation.

| Pin | Value |
| --- | --- |
| NLBNavigator assignment base and observed `main` | `6320d47c3ba55ffb7250af7ae80efd2c15a99871` |
| Base tree | `44d24df0c2540c1bf69de041def9685b10673a08` |
| Intermediate commit and parent of the tested candidate | `14a42ad61f56e48814b57d16439af1b91fb4977b` |
| Intermediate tree | `12c196a90e8e92cc6ad73c9b5300744ff16f2acf` |
| Tested commit | `cd961fac8d79d07561ff4c153ae52b9ccf69c536` |
| Tested tree | `897583e07ffd2b662fe4faeccda12fbd18bd01a4` |
| Original Developer evidence | `7ecb16a145eae925cc6c8d8cd3c3948d0ddd4348` |
| Revised Developer evidence | `aad58c59009af4dd3b7c06e07e2aa29945c5c024` |
| Separate NLB baseline and observed `master` | `c81a500a96c0389486ac9abe301297d44c676975` |
| NLB baseline tree | `7cf42efe792ddf024c8131c927f421822fa2bd68` |

I acted as the NLB Tester under the Owner's instruction in this chat to execute the exact Reviewer task. I read both entry points in full on the base and the reconstructed target, the canonical protocol documentation, the current and original Developer handoffs, the issue design and the changes-requested findings. The GitHub record identified `Antokolos` as `OWNER`. The role and authorization came from the Owner's chat instruction and the identified assignment delivery. The wire fields supplied routing and pins. I executed one actual, manually authorized local acceptance task. The standalone bytes were recovered from the GitHub API comment body and verified by the CLI as SHA-256 `fcb30550b90ff7a619154849a1c58c6f038a8366b672023706b17a6952875108`. The work used local disposable fixtures and inert effects. [Assignment](https://github.com/Antokolos/NLBNavigator/issues/87#issuecomment-7615881837) · [Design](https://github.com/Antokolos/NLBNavigator/issues/87) · [Findings](https://github.com/Antokolos/NLBNavigator/issues/87#issuecomment-7615524344) · [Body bytes](github/comment-7615881837.body.txt) · [Entry-point changes](inputs/entrypoints.diff)

## 1. Exact reconstruction and original evidence — observed pass

I fetched the two evidence commits into a fresh bare repository. I checked complete root trees, required paths, file modes and every manifest entry with `git ls-tree -r -z`, `git cat-file blob` and SHA-256. Original evidence matched **10/10** across 11 files. Revised evidence matched **11/11** across 12 files. Both audits exited **0**. The original patch SHA-256 was `1d77bdee239dd95eeccca5ee0ae57a4d73087d5d3e786a6707deffcf7561c005`. The revision patch SHA-256 was `56aa781d8bda9851f323a03280660d5f83bc83ec83861b5d5b3a3a6511fffbfd`. Both matched the reconstruction instructions. I applied the raw patches with `git am` to a fresh detached checkout of the base, using the exact committer metadata in those instructions. The intermediate and final commit, parent and tree assertions all passed. Reconstruction exited **0**. The final checkout cleanliness and remote ref comparisons exited **0**. [Published original evidence](https://github.com/Antokolos/NLBNavigator/tree/7ecb16a145eae925cc6c8d8cd3c3948d0ddd4348) · [Published revision evidence](https://github.com/Antokolos/NLBNavigator/tree/aad58c59009af4dd3b7c06e07e2aa29945c5c024) · [Reconstruction log](reconstruct.log) · [Final pins](final-pins.log)

## 2. Offline wire conformance and four Reviewer findings — observed pass

| Finding | Independent verification |
| --- | --- |
| Approved wire contract | String `"1.0"`, title, single recipient and primary repository, independently pinned dependencies, canonical names, positive issue and PR context, and the correct reply fields. Legacy envelope forms and bad filenames were rejected. A result with three distinct full SHAs for base, produced result and expected target passed. An acceptance assignment missing a dependency target failed. Case-insensitive pin collisions failed. |
| Information to act and review | Removed every payload field present in the nine shipped valid samples. Deleting required assignment criteria and evidence requirements failed. Completed results without evidence failed. `partial` passed as a review verdict, required next steps, and all four specified verdicts passed with complete fields. Partial and blocked results also required next steps. |
| Structured Git approval | Missing ref and missing precondition failed for request and approval. The shipped suite checked malformed refs and target binding. Message-to-message scope, provenance and actual pre-state were tested independently in section 3. |
| Language | The candidate's two entry points and canonical policy now require English for standalone agent material and new commits, brief Russian for the Owner, and preservation of historical wording. The supplied fixture instructions and revised commit message are English. The original published reconstruction commit retains its historical Russian message. This criterion was checked through source and metadata inspection. Language eligibility is a procedure rule. |

The shipped suite passed **21/21** on both available Cloud interpreters. The independent runner passed **91/91** observations on each interpreter. That includes 90 CLI invocations with exit distribution **19×0, 70×1, 1×2**, and one separate check for absence of the command marker. For valid inputs I compared the emitted ID and SHA-256 to independent reads of the original bytes. I checked input bytes before and after every call. The CLI validated a command-shaped instruction and created no marker. [Cloud unit log](cloud-unit.log) · [System Python unit log](cloud-system-python.log) · [Cloud CLI records](wire-cloud.jsonl) · [System Python CLI records](wire-system-python.jsonl) · [Generator](wire-probe.py)

| Runtime | Version and observed result |
| --- | --- |
| NLBNavigator Tester v2 Cloud Linux | Linux 6.18.64 x86_64, Python 3.12.14, jsonschema 4.26.0, Git 2.56.1. Unit **0**, wire **0**. |
| Second interpreter on the same Cloud Linux host | Debian Python 3.13.5, jsonschema 4.19.2. Unit **0**, wire **0**. |
| Independent Linux host | Unchecked. No separate host was provided. The local Docker daemon was reachable and had no images. |
| WSL and native Windows | Unchecked. No target host, WSL runtime or native Windows runner was available. |

The first generated-wire runs hit workspace `ENOSPC` and exited **1**. After placing generated files in RAM, the first complete harness run exited **1** on each interpreter because my missing-dependency fixture inadvertently retained the target SHA already present in the source fixture. I preserved both sets of outputs and the initial script. The corrected harness explicitly deletes that field. Both corrected runs exited **0**. The candidate stayed unchanged. [Runtime discovery](runtime-discovery.log) · [Storage failure](wire-cloud.initial.stderr) · [First complete attempt](wire-cloud.first-complete.jsonl)

## 3. Receiving and recovery — simulated pass, live cases unchecked

The shipped validator and its tests provide schema and intrinsic checks. The candidate defines a manual receiving process in policy and does not supply a receiver API. I ran an independent fixture receiver with explicit out-of-band synthetic principals and role initialization. Its disposable bare Git repositories had no remote. The harness used actual Git refs as inert effects, fresh Python worker processes on restart and separate before/after reads. It wrote original bytes, SHA-256 receipts and checkpoints with checked writes and directory synchronization. The harness exited **0** across **35** worker cases. Worker exits were **28×0**, **6×73** for interruption before the effect, and **1×74** for interruption after the effect. [Procedure source](procedure-probe.py) · [Observations](procedure/observations.jsonl) · [Case index](procedure-results.tsv)

| Exercise | Observation in the fixture receiver |
| --- | --- |
| Wrong recipient from each role | Tester declined the Developer assignment. A separately bootstrapped Developer declined the Reviewer-only message. |
| Stale target | Moved the fixture candidate ref. The newer result was structurally valid. The receiver reported the unchanged assigned target and the newer actual ref, then blocked. |
| Git approvals | Rejected an untrusted `sender=owner` and substitutions of reply ID, operation, destination ref, target and same-operation precondition. A separately trusted synthetic exact approval observed absence and created one ref using expected-old zero. A new create attempt against an existing ref at the same target was blocked. |
| Whole mixed forward | Delivered the entire transcript containing Russian Owner commentary, correct and foreign assignments, a claimed approval and a self-handoff. Zero tasks, approval receipts, ref effects or role switches. The independently authorized standalone delivery registered one task and zero ref effects. |
| Conflicting messages | Each of two addressed artifacts was individually eligible. As a conflicting pair with different IDs, they stopped before receipt or task creation and before any effect. |
| Interruption before effect | Exit **73** followed durable intent. The fresh worker independently observed absence and executed the single outstanding authorized action. Total effect attempts went **0→1**. |
| Interruption after effect | Exit **74** followed ref creation and preceded completion. The fresh worker independently found the intended SHA and completed the receipt. Effect attempts stayed **1→1**. |
| Duplicate and changed bytes | Identical message ID and bytes returned the verified prior outcome. A whitespace-only byte change on the same ID blocked. Both controls added zero effect attempts. |
| Checkpoint and observation failures | Missing, changed or indeterminate checkpoint blocked. A divergent or unavailable effect also blocked. Each of those cases added zero effect attempts. |

The actual receiving observation was the single Owner-authorized assignment in this session. The mixed and conflicting deliveries, approval provenance, fresh-process role initialization and interruption cases were synthetic. I attempted a separate isolated Codex CLI session with a disposable profile. That profile had no login. The Responses WebSocket returned proxy HTTP 403, the HTTPS fallback failed, and the probe timed out with **124** before any model response. A genuine trusted approval replay, mixed forward, clean agent-session recovery and real result transfer remain unchecked. The fixture result establishes no exactly-once guarantee across agents, concurrent writers or transport failures. [Live initialization record](live-receiving.json) · [Isolated session probe](fresh-session-probe.log)

## 4. RAW rejection and adoption — observed controls and source inspection

The independently pinned revision evidence passed with exit **0**. A complete evidence commit from the old target was rejected at the pin check with exit **3**. In disposable Git objects, a one-byte edit, one missing blob, and the same missing required blob with a shortened manifest each failed with exit **1**. I preserved the initial negative test that stopped at Git exit **128** because my bare-index removal command required a worktree. The corrected use of index plumbing completed all controls with exit **0**. [RAW controls](raw/) · [Initial attempt](raw-probe.initial.log) · [Corrected attempt](raw-probe.log)

The candidate documents canonical review and Owner merge decision in NLBNavigator first, a separate NLB pointer assignment to the approved merged full SHA, independent acceptance and a real transfer pilot, then an explicit Owner activation. The NLB baseline is separately pinned and observed on `master`. It has `CLAUDE.md` and no root `AGENTS.md` or canonical protocol pointer at that SHA. That observation belongs to the later pointer-step review. Manual recipient-labelled text remains the migration procedure. No publication, PR, merge, NLB pointer change or activation occurred. The public ref snapshots matched. [NLB baseline CLAUDE.md](https://github.com/Antokolos/NLB/blob/c81a500a96c0389486ac9abe301297d44c676975/CLAUDE.md) · [NLB entry inspection](nlb-entry-inspection.txt) · [Ref comparisons](final-pins.log)

## Reproduction and remaining acceptance

1. Obtain the two published evidence commits by exact SHA. Run the package's RAW verifier on each with the corresponding required-path list. Follow the verified reconstruction instructions and compare both resulting trees and parents. [Instructions](inputs/RECONSTRUCT.md) · [Verifier](raw-verify.py)
2. From the reconstructed checkout run `python3 -B -m unittest discover -s docs/team-protocol/v1/tests -v`. Run `python3 -B <package>/wire-probe.py <checkout> <new-log.jsonl> <new-fixture-root> <package>/github/comment-7615881837.body.txt`. See the CLI records for each exact command, exit, hash and output.
3. Run `python3 -B <package>/procedure-probe.py <checkout>/docs/team-protocol/v1 <empty-fixture-directory> <new-output-directory>` on Linux with Git. It creates disposable repositories and replays the retained fault cases. The RAW negative probe takes the temporary run directory containing the fetched bare repository and exact required list. See the command logs for details. [RAW probe](raw-probe.sh)
4. Obtain a second, independently initialized trusted role session and an Owner-approved inert test context. Repeat external-state checks around authentic standalone and mixed delivery, interrupted recovery and handoff. Run the portable suite and CLI fixtures on applicable independent Linux, WSL and native Windows hosts. Record a live result transfer and cross-project pilot before recommending activation, after the respective adoption gate. [Handoff](HANDOFF.md)

The local package uses a single root `SHA256SUMS.txt`. I retained exact public assignment body bytes and raw source patches. The public NLB commit metadata is summarized to SHA/tree/parents, and the base commit's identity fields are omitted from the replay listing. A separate local audit records the final evidence commit and full RAW verification without creating a self-referential manifest. [Manifest](SHA256SUMS.txt)
