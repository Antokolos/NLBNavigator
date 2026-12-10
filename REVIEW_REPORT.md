# Issue #28 · independent WolvesDlg diagnostic acceptance

**Verdict: PASS for the requested WolvesDlg → page23 diagnostic.** The fresh traces independently establish one successful, command-bound entry event per engine and cover the required controls. Final acceptance remains with the Reviewer.

Tested commit `1bb09eae84159944b37fc343814ee5ba89fe36a9`, parent `6320d47c3ba55ffb7250af7ae80efd2c15a99871`, tree `9e4f903b4a4490a9a6ec48f62a92cdf1837ca217`. The developer evidence `a98b9af9f98368cae5fa5dc82d0bb772b005d0de` passed 54/54 raw Git blob checks in a 55-file tree. The patch SHA-256 `6118240a0e67d61c8923c9795e9b1b9c88cc504e03e9f77847252845be8c8c61` matched, and the published committer metadata reproduced all three Git objects. [Developer evidence](https://github.com/Antokolos/NLBNavigator/tree/a98b9af9f98368cae5fa5dc82d0bb772b005d0de) · [Reconstruction instructions](https://github.com/Antokolos/NLBNavigator/blob/a98b9af9f98368cae5fa5dc82d0bb772b005d0de/RECONSTRUCT.md) · [Raw audit](logs/developer-raw.stdout) · [Exact revision](logs/exact-revision.stdout)

The Tester read the base AGENTS.md, CLAUDE.md and developer Handoff. The build used the published Tester v2 prefix in a new tmpfs directory, with the pinned SDL libraries and separate profiles for each run. The fresh executable SHA-256 is `256211943559cb2c47c586224aae04684fcbb18e5a6de29453f501ab5bce962b`. The checkout stayed at the exact clean candidate. Fixture changes lived in disposable copies or overlays. [Build identity](logs/player-sha.stdout) · [Build command](logs/configure.command.txt) · [Library resolution](logs/ldd.stdout)

| Input | Pinned SHA |
| --- | --- |
| Wolfman book | `888b4b7a7a564693274f53341728ee9f3b4c2879` |
| INSTEAD export | `0db8d2c611faa596987baaf041763ef6c9282484` |
| INSTEAD theme | `1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e` |
| INSTEAD 3.5.2 source | `85c0244fb04fb0359135bc45165b2d2d02d22d53` |

## 1. Exact event and primary join

Both engines emitted exactly one `edge_followed` for `enter:f293bb53-86f5-4600-ac29-3b60e8da760e` from WolvesDlg to `e10b657b-d06c-4b34-be66-a7322266755c` with `trigger=auto`. In each diagnostic stream the next row is `snapshot_begin` with the same `input_ref`. The reference matched exactly one successful primary record for the single selection from page16 in each engine.

| Engine | Choice identity | Main snapshot | Event stream |
| --- | --- | --- | --- |
| SDL | Enabled choice index 1 is «Направо» at [index 123](parts/positive-sdl/state-log.jsonl/part-003.txt#L27). `clickchoice:1` | [index 124](parts/positive-sdl/state-log.jsonl/part-003.txt#L28), success and page23 | [Event then marker](positive-sdl/events.jsonl#L1-L2) |
| INSTEAD | «Направо» is `act 02` at [seq 347](positive-instead/instead-state.tsv#L348) in the page16 choices room | [seq 355](positive-instead/instead-state.tsv#L356), successful scene, logical page23 and actual room `v_e10b657b_d06c_4b34_be66_a7322266755c` | [Event then marker](positive-instead/events.jsonl#L1-L2) |

The six traced values match before and after the choice in both engines. `wolfiness=2`, `hp=3`, `barExit=true`, `forestExit=false`, `wolvesTalk=false`, `guardDone=false`. INSTEAD `location_id` also matches the actual target room in the positive run.

## 2. Redraw, cancellation and nested-click controls

- **SDL redraw.** The two screenshot/redraw commands completed on page23 at [index 127](parts/positive-sdl/state-log.jsonl/part-003.txt#L31) and [index 128](parts/positive-sdl/state-log.jsonl/part-003.txt#L32). The stream still contains one entry.
- **INSTEAD redraw.** The two published-recipe captures completed on page23 and reused the same scene. An additional disposable overlay issued two actual `look` calls after the original entry snapshot. [seq 358](actual-instead-redraw/instead-state.tsv#L359) and [seq 363](actual-instead-redraw/instead-state.tsv#L364) both show page23 and its actual room. The entry stream stayed at one. [Redraw markers](actual-instead-redraw/session.log) · [Entry stream](actual-instead-redraw/events.jsonl)
- **SDL cancellation.** `p2Attempt` changed from false at [index 97](parts/sdl-cancel/state-log.jsonl/part-002.txt#L48) to true at [index 98](parts/sdl-cancel/state-log.jsonl/part-002.txt#L49), where the actual page is WolvesDlg. The disposable target sets the flag before returning false. The event file contains zero rows. [Fixture recipe](reproduction/make-fixtures.py) · [Event file](sdl-cancel/events.jsonl)
- **INSTEAD cancellation.** The target callback logged `return=false`. The fixture checked `stead.here()` before entry and after rollback. The primary scene at [seq 355](instead-cancel/instead-state.tsv#L356) reports actual room `v_f293bb53_86f5_4600_ac29_3b60e8da760e`. Its logical page still reports `e10b657b-d06c-4b34-be66-a7322266755c`. The actual room and fixture markers establish rollback despite stale logical location. The event file contains zero rows. [Attempt and rollback markers](instead-cancel/session.log) · [Event file](instead-cancel/events.jsonl)
- **SDL nested click.** The event resolves to the child click at [index 98](parts/sdl-nested/state-log.jsonl/part-002.txt#L49). The enclosing command has its own later successful snapshot at [index 99](parts/sdl-nested/state-log.jsonl/part-002.txt#L50). [Nested event stream](sdl-nested/events.jsonl)

## 3. Validation and compatibility

The independent validator rejected missing, duplicate, wrong-command and wrong-target primary snapshots in each engine. Controls were altered in memory. The Developer verifier also rejected missing and mismatched primary snapshots when run against the fresh evidence. [Independent results](fresh-summary.json) · [Developer verifier output](logs/developer-verifier-on-fresh.stdout)

The unabridged diagnostics-off route completed in SDL (34 steps, 151 primary rows) and INSTEAD (34 steps, 431 primary rows). No diagnostic output files were found in either runtime directory. Historical PR84 files parsed without a new stream, with 151 SDL and 431 INSTEAD records. [Diagnostics-off SDL report](disabled-sdl/route-report.json) · [Diagnostics-off INSTEAD report](disabled-instead-retry/route-report.json) · [Historical hashes](logs/historical-sha.stdout)

## 4. Developer-disclosed limits

| Limit | What was established |
| --- | --- |
| Redirection | **Source inspection.** SDL requires one transition, no immediate GOTO and the intended final target. INSTEAD requires one `stead.go` to the target, one accepted enter callback and the actual target room. The rollback controls exercise rejected entry, while a redirected entry remains untested at runtime. [SDL guard](https://github.com/Antokolos/NLBNavigator/blob/a98b9af9f98368cae5fa5dc82d0bb772b005d0de/wolves-entry.patch#L28-L37) · [INSTEAD guard](https://github.com/Antokolos/NLBNavigator/blob/a98b9af9f98368cae5fa5dc82d0bb772b005d0de/wolves-entry.patch#L332-L354) |
| Deferred autos | **Source inspection.** SDL collects events within an active script-command frame. INSTEAD reports `edge_attribution_gap` for the matching successful edge outside the choice frame. The positive traces cover immediate entry within the observed input. Deferred execution remains untested and is outside this acceptance claim. [SDL frame](https://github.com/Antokolos/NLBNavigator/blob/a98b9af9f98368cae5fa5dc82d0bb772b005d0de/wolves-entry.patch#L91-L110) · [Lua attribution gap](https://github.com/Antokolos/NLBNavigator/blob/a98b9af9f98368cae5fa5dc82d0bb772b005d0de/wolves-entry.patch#L343-L354) |
| Exception in nested command | **Runtime + source.** Injected ENOSPC on the nested child's marker write returned exit 2. The partial entry refers to child index 97. The primary ends at 96, with neither child nor enclosing snapshot committed. The C++ frame restores its parent slot on stack unwind. Lua `scoped` restores state and rethrows. A Lua nested exception and continuation after the C++ exception remain untested. [Nested fault](logs/sdl-nested-diagnostic-failure.stderr) · [Frame restoration](https://github.com/Antokolos/NLBNavigator/blob/a98b9af9f98368cae5fa5dc82d0bb772b005d0de/wolves-entry.patch#L91-L98) · [Lua scoped wrapper](https://github.com/Antokolos/NLBNavigator/blob/a98b9af9f98368cae5fa5dc82d0bb772b005d0de/wolves-entry.patch#L292-L301) |
| Write failure after log open | **Runtime + source.** SDL using `--state-log /dev/full` failed on snapshot flush with exit 2. A second control allowed the diagnostic file to open and the entry event to flush, then returned ENOSPC on the marker write. Exit 2, only a partial event referring to index 97, primary ends at 96. The validator rejected the partial stream. INSTEAD checks both write and close in `append_line` and propagates diagnostic failure. INSTEAD storage failure remains source-inspected only. [Primary write failure](logs/sdl-primary-write-failure.stderr) · [Diagnostic write failure](logs/sdl-diagnostic-write-failure.stderr) · [Partial event](sdl-diagnostic-write-failure/events.jsonl) |

These limits bound the verdict to this route and synchronous automatic entry. Acceptance does not establish generic coverage of redirected or deferred autos, recovery after an exception or atomic publication of both streams. A consumer must require a matching primary snapshot even when an entry event has flushed.

## 5. Commands, failures and handoff

The command lines, stderr, stdout and exit codes are retained. The positive pair and all required final controls returned 0. The deliberate write-failure commands returned 2. The first scratch preflight rejected duplicate mount views before checkout. The first controls wrapper exited 1 before launching either engine because the common directory already existed. The first diagnostics-off INSTEAD launch exited 1 in Openbox before the first game step. The serialized retry under the stock private X11 supervisor finished successfully. The original diagnostics are retained separately. [Exit codes](exit-codes.tsv) · [First Openbox failure](disabled-instead/failure.jsonl) · [Retry process](disabled-instead-retry/process.json) · [First wrapper failure](preflight-controls.txt)

The proposed evidence branch is `evidence/issue-28-wolves-entry-tester-1bb09ea`. The local package contains both primary streams, disposable fixture sources and the acceptance validators. Published supports and refs require separate Owner approval. [Handoff](HANDOFF.md) · [Evidence manifest](SHA256SUMS.txt) · [Split index](SPLIT_FILES.json)
