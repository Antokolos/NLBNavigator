"""Build a review handoff from the independently verified acceptance output."""
import json
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
metrics = json.loads((root / "fresh-summary.json").read_bytes())
d = json.loads((root / "developer-metadata.json").read_bytes())
ready = json.loads((root / "ready.json").read_bytes())
head, base, tree = (root / "logs/exact-revision.stdout").read_text().splitlines()
after = (root / "logs/exact-revision-final.stdout").read_text().splitlines()
assert [head, base, tree] == after
sha = (root / "logs/player-sha.stdout").read_text().split()[0]
expected = {
    "wolfman": "888b4b7a7a564693274f53341728ee9f3b4c2879",
    "instead_export": "0db8d2c611faa596987baaf041763ef6c9282484",
    "base_theme": "1a07e0ffc0a1e8402b9d47a104d88d3f33204a7e",
    "instead_engine": "85c0244fb04fb0359135bc45165b2d2d02d22d53",
}
assert d["pins"] == expected
assert ready["pins"]["wolfman"]["commit"] == expected["wolfman"]
assert ready["pins"]["instead-am_i_a_monster_vn"]["commit"] == expected["instead_export"]
assert ready["pins"]["instead"]["commit"] == expected["base_theme"]
status = dict(line.split("\t") for line in (root / "exit-codes.tsv").read_text().splitlines()[1:])
for key in ("positive-instead", "positive-sdl", "instead-cancel", "sdl-cancel", "sdl-nested",
            "actual-instead-redraw", "disabled-sdl", "disabled-instead-retry", "historical-sdl",
            "historical-instead", "verify-fresh", "build", "developer-verifier-on-fresh"):
    assert status[key] == "0", key
for key in ("sdl-primary-write-failure", "sdl-diagnostic-write-failure", "sdl-nested-diagnostic-failure"):
    assert status[key] == "2", key

developer_sha = "a98b9af9f98368cae5fa5dc82d0bb772b005d0de"
repo = "https://github.com/Antokolos/NLBNavigator"
published = f"{repo}/blob/{developer_sha}"
patch = "6118240a0e67d61c8923c9795e9b1b9c88cc504e03e9f77847252845be8c8c61"
branch = "evidence/issue-28-wolves-entry-tester-1bb09ea"
edge = "enter:f293bb53-86f5-4600-ac29-3b60e8da760e"
target = "e10b657b-d06c-4b34-be66-a7322266755c"
target_room = "v_" + target.replace("-", "_")
test_metadata = {
    "issue": 28, "candidate": head, "parent": base, "tree": tree, "developer_evidence": developer_sha,
    "patch_sha256": patch, "tested_player_sha256": sha, "verdict": "PASS (assignment scope)",
    "recipe": (root / "recipe-ref").read_text().strip(),
    "tester_version": "cecfgver_6b142e7e20488199b17762b68ca95ee2",
    "install_key": ready["key"], "pins": expected, "proposed_evidence_ref": branch, "published": False,
    "versions": (root / "logs/versions.stdout").read_text(),
}
(root / "metadata.json").write_text(json.dumps(test_metadata, ensure_ascii=False, indent=2) + "\n")


def anchor(path, index, field):
    file = root / path
    raw = file.read_bytes()
    part_size, part, n, found = 0, 1, 0, False
    for line in raw.splitlines(keepends=True):
        if len(raw) > 350_000 and part_size and part_size + len(line) > 300_000:
            part_size, part, n = 0, part + 1, 0
        n += 1
        part_size += len(line)
        if (field == "index" and json.loads(line)["index"] == index
                or field == "seq" and line.split(b"\t", 1)[0] == str(index).encode()):
            found = True
            break
    assert found
    if len(raw) > 350_000:
        path = f"parts/{path}/part-{part:03d}.txt"
    return f"[{field} {index}]({path}#L{n})"


def sdl(path, index):
    return anchor(f"{path}/state-log.jsonl", index, "index")


def tsv(path, index):
    return anchor(f"{path}/instead-state.tsv", index, "seq")


a, b = metrics["sdl"], metrics["instead"]
active = metrics["instead_active_redraw"]
nested = metrics["nested"]
cancel_s = metrics["sdl_cancel"]
cancel_i = metrics["instead_cancel"]
fault = metrics["sdl-diagnostic-write-failure"]
nfault = metrics["sdl-nested-diagnostic-failure"]
disabled_sdl = metrics["disabled-sdl"]
disabled_instead = metrics["disabled-instead-retry"]

report = [
    "# Issue #28 · independent WolvesDlg diagnostic acceptance", "",
    "**Verdict: PASS for the requested WolvesDlg → page23 diagnostic.** The fresh traces independently "
    "establish one successful, command-bound entry event per engine and cover the required controls. "
    "Final acceptance remains with the Reviewer.", "",
    f"Tested commit `{head}`, parent `{base}`, tree `{tree}`. "
    f"The developer evidence `{developer_sha}` passed 54/54 raw Git blob checks in a 55-file tree. "
    f"The patch SHA-256 `{patch}` matched, and the published committer metadata reproduced all three Git objects. "
    f"[Developer evidence]({repo}/tree/{developer_sha}) · [Reconstruction instructions]({published}/RECONSTRUCT.md) · "
    "[Raw audit](logs/developer-raw.stdout) · [Exact revision](logs/exact-revision.stdout)", "",
    "The Tester read the base AGENTS.md, CLAUDE.md and developer Handoff. The build used the published Tester v2 "
    "prefix in a new tmpfs directory, with the pinned SDL libraries and separate profiles for each run. "
    f"The fresh executable SHA-256 is `{sha}`. The checkout stayed at the exact clean candidate. "
    "Fixture changes lived in disposable copies or overlays. [Build identity](logs/player-sha.stdout) · "
    "[Build command](logs/configure.command.txt) · [Library resolution](logs/ldd.stdout)", "",
    "| Input | Pinned SHA |",
    "| --- | --- |",
    f"| Wolfman book | `{expected['wolfman']}` |",
    f"| INSTEAD export | `{expected['instead_export']}` |",
    f"| INSTEAD theme | `{expected['base_theme']}` |",
    f"| INSTEAD 3.5.2 source | `{expected['instead_engine']}` |", "",
    "## 1. Exact event and primary join", "",
    f"Both engines emitted exactly one `edge_followed` for `{edge}` from WolvesDlg "
    f"to `{target}` with `trigger=auto`. In each diagnostic stream the next row is "
    "`snapshot_begin` with the same `input_ref`. The reference matched exactly one successful "
    "primary record for the single selection from page16 in each engine.", "",
    "| Engine | Choice identity | Main snapshot | Event stream |",
    "| --- | --- | --- | --- |",
    f"| SDL | Enabled choice index 1 is «Направо» at {sdl('positive-sdl', a['before'])}. "
    f"`{a['command']}` | {sdl('positive-sdl', a['input'])}, success and page23 | "
    "[Event then marker](positive-sdl/events.jsonl#L1-L2) |",
    f"| INSTEAD | «Направо» is `act 02` at {tsv('positive-instead', b['before'])} "
    f"in the page16 choices room | {tsv('positive-instead', b['input'])}, successful scene, "
    f"logical page23 and actual room `{target_room}` | [Event then marker](positive-instead/events.jsonl#L1-L2) |", "",
    "The six traced values match before and after the choice in both engines. "
    "`wolfiness=2`, `hp=3`, `barExit=true`, `forestExit=false`, `wolvesTalk=false`, `guardDone=false`. "
    "INSTEAD `location_id` also matches the actual target room in the positive run.", "",
    "## 2. Redraw, cancellation and nested-click controls", "",
    f"- **SDL redraw.** The two screenshot/redraw commands completed on page23 at "
    f"{sdl('positive-sdl', a['redraw_capture_records'][0])} and "
    f"{sdl('positive-sdl', a['redraw_capture_records'][1])}. The stream still contains one entry.",
    f"- **INSTEAD redraw.** The two published-recipe captures completed on page23 and reused the same scene. "
    f"An additional disposable overlay issued two actual `look` calls after the original entry snapshot. "
    f"{tsv('actual-instead-redraw', active['redraws'][0])} and {tsv('actual-instead-redraw', active['redraws'][1])} "
    f"both show page23 and its actual room. The entry stream stayed at one. "
    "[Redraw markers](actual-instead-redraw/session.log) · [Entry stream](actual-instead-redraw/events.jsonl)",
    f"- **SDL cancellation.** `p2Attempt` changed from false at {sdl('sdl-cancel', cancel_s['before'])} "
    f"to true at {sdl('sdl-cancel', cancel_s['input'])}, where the actual page is WolvesDlg. "
    "The disposable target sets the flag before returning false. The event file contains zero rows. "
    "[Fixture recipe](reproduction/make-fixtures.py) · [Event file](sdl-cancel/events.jsonl)",
    f"- **INSTEAD cancellation.** The target callback logged `return=false`. "
    f"The fixture checked `stead.here()` before entry and after rollback. The primary scene at "
    f"{tsv('instead-cancel', cancel_i['input'])} reports actual room `{cancel_i['restored_room']}`. "
    f"Its logical page still reports `{cancel_i['logical_page']}`. The actual room and fixture markers "
    "establish rollback despite stale logical location. The event file contains zero rows. "
    "[Attempt and rollback markers](instead-cancel/session.log) · [Event file](instead-cancel/events.jsonl)",
    f"- **SDL nested click.** The event resolves to the child click at {sdl('sdl-nested', nested['child'])}. "
    f"The enclosing command has its own later successful snapshot at {sdl('sdl-nested', nested['parent'])}. "
    "[Nested event stream](sdl-nested/events.jsonl)", "",
    "## 3. Validation and compatibility", "",
    "The independent validator rejected missing, duplicate, wrong-command and wrong-target primary snapshots "
    "in each engine. Controls were altered in memory. The Developer verifier also rejected missing and "
    "mismatched primary snapshots when run against the fresh evidence. [Independent results](fresh-summary.json) · "
    "[Developer verifier output](logs/developer-verifier-on-fresh.stdout)", "",
    f"The unabridged diagnostics-off route completed in SDL ({disabled_sdl['route_steps']} steps, "
    f"{disabled_sdl['primary_rows']} primary rows) and INSTEAD ({disabled_instead['route_steps']} steps, "
    f"{disabled_instead['primary_rows']} primary rows). No diagnostic output files were found in either runtime "
    "directory. Historical PR84 files parsed without a new stream, with 151 SDL and 431 INSTEAD records. "
    "[Diagnostics-off SDL report](disabled-sdl/route-report.json) · "
    "[Diagnostics-off INSTEAD report](disabled-instead-retry/route-report.json) · "
    "[Historical hashes](logs/historical-sha.stdout)", "",
    "## 4. Developer-disclosed limits", "",
    "| Limit | What was established |",
    "| --- | --- |",
    f"| Redirection | **Source inspection.** SDL requires one transition, no immediate GOTO and the intended "
    f"final target. INSTEAD requires one `stead.go` to the target, one accepted enter callback and the actual "
    f"target room. The rollback controls exercise rejected entry, while a redirected entry remains untested "
    f"at runtime. [SDL guard]({published}/wolves-entry.patch#L28-L37) · "
    f"[INSTEAD guard]({published}/wolves-entry.patch#L332-L354) |",
    f"| Deferred autos | **Source inspection.** SDL collects events within an active script-command frame. "
    f"INSTEAD reports `edge_attribution_gap` for the matching successful edge outside the choice frame. "
    f"The positive traces cover immediate entry within the observed input. Deferred execution remains "
    f"untested and is outside this acceptance claim. [SDL frame]({published}/wolves-entry.patch#L91-L110) · "
    f"[Lua attribution gap]({published}/wolves-entry.patch#L343-L354) |",
    f"| Exception in nested command | **Runtime + source.** Injected ENOSPC on the nested child's marker write "
    f"returned exit 2. The partial entry refers to child index {nfault['partial_event_input']}. "
    f"The primary ends at {nfault['last_primary_index']}, with neither child nor enclosing snapshot "
    f"committed. The C++ frame restores its parent slot on stack unwind. Lua `scoped` restores state "
    f"and rethrows. A Lua nested exception and continuation after the C++ exception remain untested. "
    f"[Nested fault](logs/sdl-nested-diagnostic-failure.stderr) · "
    f"[Frame restoration]({published}/wolves-entry.patch#L91-L98) · "
    f"[Lua scoped wrapper]({published}/wolves-entry.patch#L292-L301) |",
    f"| Write failure after log open | **Runtime + source.** SDL using `--state-log /dev/full` "
    f"failed on snapshot flush with exit 2. A second control allowed the diagnostic file to open and the entry "
    f"event to flush, then returned ENOSPC on the marker write. Exit 2, only a partial event referring to "
    f"index {fault['partial_event_input']}, primary ends at {fault['last_primary_index']}. The validator rejected "
    f"the partial stream. INSTEAD checks both write and close in `append_line` and propagates diagnostic "
    f"failure. INSTEAD storage failure remains source-inspected only. "
    f"[Primary write failure](logs/sdl-primary-write-failure.stderr) · [Diagnostic write failure]"
    f"(logs/sdl-diagnostic-write-failure.stderr) · [Partial event](sdl-diagnostic-write-failure/events.jsonl) |", "",
    "These limits bound the verdict to this route and synchronous automatic entry. Acceptance does not "
    "establish generic coverage of redirected or deferred autos, recovery after an exception or atomic publication "
    "of both streams. A consumer must require a matching primary snapshot even when an entry event has flushed.", "",
    "## 5. Commands, failures and handoff", "",
    "The command lines, stderr, stdout and exit codes are retained. The positive pair and all required "
    "final controls returned 0. The deliberate write-failure commands returned 2. The first scratch "
    "preflight rejected duplicate mount views before checkout. The first controls wrapper exited 1 before "
    "launching either engine because the common directory already existed. The first diagnostics-off INSTEAD "
    "launch exited 1 in Openbox before the first game step. The serialized retry under the stock private "
    "X11 supervisor finished successfully. The original diagnostics are retained separately. "
    "[Exit codes](exit-codes.tsv) · [First Openbox failure](disabled-instead/failure.jsonl) · "
    "[Retry process](disabled-instead-retry/process.json) · [First wrapper failure](preflight-controls.txt)", "",
    "The proposed evidence branch is `" + branch + "`. The local package contains both primary streams, "
    "disposable fixture sources and the acceptance validators. Published supports and refs require separate "
    "Owner approval. [Handoff](HANDOFF.md) · [Evidence manifest](SHA256SUMS.txt) · [Split index](SPLIT_FILES.json)",
]
(root / "REVIEW_REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
(root / "HANDOFF.md").write_text(
    f"# Handoff · issue #28 · WolvesDlg entry acceptance\n\n"
    f"Independent local verdict **PASS** on `{head}` (parent `{base}`, tree `{tree}`). "
    f"Start with the SDL `{a['ref']}` and INSTEAD `{b['ref']}` joins, the two actual-room redraws, both rollback traces "
    "and the nested child/parent records. The report separates observed behavior from the source-only redirection "
    "and deferred-auto cases, and records the real post-open SDL failure. "
    "[Review report](REVIEW_REPORT.md) · [Fresh assertions](fresh-summary.json)\n\n"
    f"The prepared publication ref is `{branch}`. Independent Reviewer verification is pending. Obtain separate "
    "Owner approval for the exact evidence SHA before publishing the primary text streams. On approval, audit RAW "
    "bytes and reconstruct split files before and after the push as specified by AGENTS.md.\n",
    encoding="utf-8",
)
