"""Проверки плана, отказов и изоляции парного Wolfman save/load."""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from contextlib import contextmanager
from dataclasses import replace
from graphlib import CycleError
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import quote

from check_wolfman_paired_save_load import (Matrix, owned_file, prepare_output, preserve_partial_trace,
                                          run_plan, strict_result, verify_comparator, verify_transfer)
from save_load_process import Cancellation, private_bus, run_command, supervise
from save_load_semantics import (EXPECTED_INSTEAD_ERRORS, INSTEAD, SDL, SLOTS, TRACE_COLUMNS,
                                compare_phase, equal, file_sha256, instead_slot_events, projection,
                                prove_sdl_slot, prove_without_saves, raw_rows, reject_missing,
                                slot_events, verify_phase)
from wolfman_save_load_cases import A, A1, HERE, OPTIONS, TITLE, build_phases, ordered_phases, write_routes

HEALTHY = {"clean": True, "leftover": False, "timed_out": False, "cancelled": False, "exit": 0}
FLAGS = ("barExit", "forestExit", "wolvesTalk", "guardDone")
TSV_HEADER = "# " + "\t".join(TRACE_COLUMNS) + "\n"


def title_row(seq=1, command="look"):
    return dict(kind="scene", seq=seq, command=command, page_id=TITLE, screen_kind="page",
                end_screen=False, portion_index=0, portion_count=0, more=False,
                rendered="\n", background="images/title.jpg", wolfiness="0", hp="0",
                **dict.fromkeys(FLAGS, "false"))


def tsv_row(row):
    values = (row.get(column, "") for column in TRACE_COLUMNS)
    return "\t".join(quote(str(value).lower() if isinstance(value, bool) else str(value))
                     for value in values) + "\n"


def sdl_choices(index, command, screen="choices"):
    return dict(index=index, command=command, ok=True, screen=screen, finished=False, pageId=A,
                model={"finished": False, "pageImage": {"file": "3.png"},
                       "choices": [{"text": label, "enabled": True} for label in OPTIONS]},
                portion={"index": 1, "count": 2, "more": False, "visible": []},
                variables=dict(wolfiness=0, hp=2, **dict.fromkeys(FLAGS, False)))


DETACHED_GAME = """
import json, os, signal, time
read, write = os.pipe()
child = os.fork()
if not child:
    os.close(read)
    os.setsid()
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    os.write(write, b'x')
    os.close(write)
    time.sleep(30)
    os._exit(0)
os.close(write)
assert os.read(read, 1) == b'x'
os.close(read)
print(json.dumps({'leader': os.getpid(), 'detached': child}), flush=True)
time.sleep(30)
"""


def wait_ready(path):
    deadline = time.monotonic() + 8
    while time.monotonic() < deadline:
        if path.is_file():
            line = path.read_text(encoding="utf-8")
            if line.endswith("\n"):
                return json.loads(line)
        time.sleep(0.025)
    raise RuntimeError(f"Нет отметки готовности: {path}")


def save_fixture(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def synthetic_coordinator(root):
    # Используем настоящий Matrix: подменяются только бинарники и вывод раннера.
    def start_game(command, logs, cwd, _timeout, *, cancellation, **_kwargs):
        output = Path(command[command.index("--output") + 1])
        if output.name == SDL:
            output.mkdir()
            (output / "state-log.jsonl").write_bytes(b'{"synthetic_partial":true}\n')
        else:
            overlay = output / "instead-game-overlay"
            overlay.mkdir(parents=True)
            (overlay / ".nlb-test-trace.tsv").write_text(TSV_HEADER + "1", encoding="utf-8")
        return run_command([sys.executable, "-c", DETACHED_GAME], logs, cwd, 25,
                           cancellation=cancellation)

    phases = {phase.name: phase for phase in build_phases()}
    args = SimpleNamespace(player="synthetic-sdl", instead_binary="synthetic-instead", book="book",
                           theme="theme", base_theme="base-theme", game="game", case_timeout=25)
    with Cancellation().watch() as cancellation, patch("check_wolfman_paired_save_load.run_command", start_game):
        matrix = Matrix(args, root, cancellation)
        summary = run_plan([phases["corpse-baseline"], phases["baseline"]], root / "summary.json", {},
                           matrix.run_phase, cancellation)
    reaped = {}
    for engine, outcome in summary["phases"]["corpse-baseline"]["engines"].items():
        pid = outcome["process"]["monitor_pid"]
        try:
            os.waitpid(pid, os.WNOHANG)
        except ChildProcessError:
            reaped[engine] = {"pid": pid, "waitpid": "ECHILD"}
        else:
            raise RuntimeError(f"Координатор ещё владеет наблюдателем {pid}")
    save_fixture(root / "coordinator-reap.json", reaped)
    return summary["exit_code"]


@contextmanager
def process_case(name):
    parent = os.environ.get("NLB_SAVE_LOAD_TEST_OUTPUT")
    if parent:
        root = Path(parent).resolve(strict=True)
        yield Path(tempfile.mkdtemp(prefix=name + "-", dir=root))
    else:
        with tempfile.TemporaryDirectory(prefix=name + "-") as temp:
            yield Path(temp).resolve()


class PairTests(unittest.TestCase):
    def setUp(self):
        self.phases = {phase.name: phase for phase in build_phases()}
        work = tempfile.TemporaryDirectory(prefix="nlb-paired-test-")
        self.addCleanup(work.cleanup)
        self.root = Path(work.name).resolve()

    def test_full_plan_has_17_pairs_and_16_positive_comparisons(self):
        self.assertEqual(len(self.phases), 17)
        self.assertEqual(sum(not phase.empty_slot for phase in self.phases.values()), 16)
        write_routes(list(self.phases.values()), self.root / "routes")
        self.assertEqual(self.phases["choices-restart-doctor"].first_choice, 0)
        self.assertEqual(self.phases["choices-restart-corpse"].first_choice, 1)
        self.assertIn("corpse-baseline", self.phases["choices-restart-corpse"].dependencies())
        self.assertIn("choices-live", self.phases["choices-restart-corpse"].dependencies())

    def test_duplicate_unknown_and_cyclic_dependencies(self):
        base = self.phases["baseline"]
        with self.assertRaisesRegex(ValueError, "Повторяется"):
            ordered_phases([base, base])
        with self.assertRaisesRegex(ValueError, "неизвестные зависимости"):
            ordered_phases([self.phases["a0-restart"]])
        with self.assertRaises(CycleError):
            ordered_phases([replace(base, comparisons=(("title", "corpse-baseline", "title"),)),
                            replace(self.phases["corpse-baseline"],
                                    comparisons=(("title", "baseline", "title"),))])

    def test_blocked_slot_and_baseline_dependencies_fail_suite(self):
        calls = []

        def execute(phase, _):
            calls.append(phase.name)
            return {"status": "failed" if phase.name in ("baseline", "corpse-baseline") else "passed"}

        summary = self.root / "summary.json"
        result = run_plan(list(self.phases.values()), summary, {}, execute)
        self.assertFalse(result["ok"])
        self.assertEqual(result["phases"]["cycles"]["status"], "blocked")
        self.assertEqual(result["phases"]["choices-restart-corpse"]["status"], "blocked")
        self.assertNotIn("a0-restart", calls)
        self.assertIn("ending", calls)
        self.assertEqual(json.loads(summary.read_text()), result)
        self.assertFalse(summary.with_suffix(".json.tmp").exists())

    def test_successful_exit_without_semantic_success_blocks_slot(self):
        names = ("baseline", "a0-write", "a0-restart")

        def execute(phase, _):
            return {"status": "failed" if phase.name == "a0-write" else "passed", "process": HEALTHY}

        result = run_plan([self.phases[name] for name in names], self.root / "summary.json", {}, execute)
        self.assertEqual(result["phases"]["a0-restart"]["status"], "blocked")
        self.assertFalse(result["ok"])

    def test_runner_one_does_not_run_or_accept_comparator(self):
        matrix = Matrix(SimpleNamespace(instead_binary="instead"), self.root)
        phases = ({"ok": False, "process": dict(HEALTHY, exit=1)}, {"ok": True, "process": HEALTHY})
        with patch.object(matrix, "run_engine", side_effect=phases), patch(
                "check_wolfman_paired_save_load.run_command", return_value=HEALTHY) as comparator:
            result = matrix.run_phase(self.phases["cycles"], {})
        self.assertEqual(result["status"], "failed")
        self.assertIsNone(result["comparator"])
        comparator.assert_not_called()

    def test_missing_runner_and_comparator_reports(self):
        with patch("save_load_semantics.raw_rows", return_value=[{}]), self.assertRaises(FileNotFoundError):
            verify_phase(self.phases["baseline"], SDL, self.root, 0, "")
        with self.assertRaises(FileNotFoundError):
            verify_comparator(self.root, self.phases["baseline"], HEALTHY)

    def test_timeout_and_other_facts_override_exit(self):
        for key, bad in (("clean", False), ("timed_out", True), ("leftover", True), ("cancelled", True),
                         ("supervisor_error", "сбой после Popen")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                strict_result(dict(HEALTHY, exit=1, **{key: bad}), 1)

    def test_unsafe_transfer_and_existing_output(self):
        new = self.root / "run"
        prepare_output(new, [])
        with self.assertRaises(FileExistsError):
            prepare_output(new, [])
        origin = self.root / "external-slot"
        origin.write_bytes(b"synthetic")
        (new / "out").symlink_to(origin)
        for relative in ("out", "../external-slot", origin):
            with self.subTest(relative=relative), self.assertRaises(ValueError):
                owned_file(new, relative)
        with self.assertRaisesRegex(ValueError, "отличается"):
            verify_transfer({"bytes": 9, "sha256": "aa"}, {"bytes": 9, "sha256": "bb"})

    def test_partial_trace_is_preserved_and_cannot_pass(self):
        overlay = self.root / "instead-game-overlay"
        overlay.mkdir()
        partial = (TSV_HEADER + "1").encode()
        (overlay / ".nlb-test-trace.tsv").write_bytes(partial)
        name = preserve_partial_trace(self.root)
        self.assertEqual(Path(name).name, "instead-state.incomplete.tsv")
        self.assertEqual(Path(name).read_bytes(), partial)
        with self.assertRaises(FileNotFoundError):
            raw_rows(self.root, INSTEAD)
        (self.root / "instead-state.tsv").write_bytes(Path(name).read_bytes())
        with self.assertRaisesRegex(ValueError, "Неполная"):
            raw_rows(self.root, INSTEAD)

    def test_fresh_tsv_requires_exact_header_complete_rows_and_contiguous_seq(self):
        path = self.root / "instead-state.tsv"
        first, second = tsv_row(title_row()), tsv_row(title_row(2))
        good = TSV_HEADER + first + second
        path.write_text(good, encoding="utf-8")
        self.assertEqual([row["seq"] for row in raw_rows(self.root, INSTEAD)], [1, 2])
        for content, message in (
            (good.replace("seq\tkind", "kind\tseq", 1), "заголовок"),
            (TSV_HEADER + first + second.rsplit("\t", 1)[0] + "\n", "Повреждённая строка"),
            (good[:-1], "Неполная"),
            (TSV_HEADER + first + first, "непрерывность seq"),
            (TSV_HEADER + first + tsv_row(title_row(3)), "непрерывность seq"),
            (TSV_HEADER + second, "непрерывность seq"),
        ):
            with self.subTest(message=message, content=content), self.assertRaisesRegex(ValueError, message):
                path.write_text(content, encoding="utf-8")
                raw_rows(self.root, INSTEAD)

    def test_fresh_tsv_with_variables_preserves_records_and_rejects_bad_columns(self):
        path = self.root / "instead-state.tsv"
        header = TSV_HEADER.rstrip("\n") + "\tvariables\n"
        variables = {"skill": False, "count": 0, "message": ""}
        payload = quote(json.dumps(variables), safe="")
        first = tsv_row(title_row()).rstrip("\n")
        second = tsv_row(title_row(2)).rstrip("\n")
        invalid_end_screen = first.rsplit("\t", 1)[0] + "\tother"
        path.write_text(f"{header}{first}\t{payload}\n{second}\t{{}}\n", encoding="utf-8")
        self.assertEqual([row["variables"] for row in raw_rows(self.root, INSTEAD)], [variables, {}])
        for content, message in (
            (f"{TSV_HEADER}{first}\t{payload}\n", "Повреждённая строка"),
            (f"{header}{first}\n", "Повреждённая строка"),
            (f"{header}{invalid_end_screen}\t{payload}\n", "Повреждённая строка"),
            (f"{header}{first}\t[]\n", "повреждены строки"),
            (f'{header}{first}\t{{"skill":[]}}\n', "некорректные значения"),
            (f"{header}{first}\t{payload}\n{first}\t{payload}\n", "непрерывность seq"),
        ):
            with self.subTest(content=content), self.assertRaisesRegex(ValueError, message):
                path.write_text(content, encoding="utf-8")
                raw_rows(self.root, INSTEAD)

    def test_rejects_choices_that_close_immediately_after_saving(self):
        phase = replace(self.phases["choices-live"], commands=(("save-choices", "save"),))
        (self.root / "playthrough.log").write_text("Сохранить в слот 1\n", encoding="utf-8")
        before, hotkey = sdl_choices(1, ""), sdl_choices(2, "key:f5")
        after, shot = sdl_choices(3, "menu:1"), sdl_choices(4, "shot:save.png")
        checkpoints = {"choices": before, "save-choices": shot}
        slot_events(phase, self.root, SDL, [before, hotkey, after, shot], checkpoints)
        with self.assertRaisesRegex(ValueError, "сразу-после-команды.*screen"):
            slot_events(phase, self.root, SDL, [before, hotkey, dict(after, screen="page"), shot], checkpoints)

    def test_rejects_a1_restored_as_a0_even_when_both_engines_agree(self):
        phase = replace(self.phases["a1-restart"], comparisons=(("load-a1", "baseline", A1),))
        a1 = dict(page=A, screen="page", index=1, count=2, more=False, visible="Последняя порция")
        a0 = dict(a1, index=0, more=True, visible="Первая порция")
        reference = {"baseline": {engine: {A1: a1} for engine in (SDL, INSTEAD)}}
        compare_phase(phase, {engine: {"load-a1": a1} for engine in (SDL, INSTEAD)}, reference)
        with self.assertRaisesRegex(ValueError, "baseline.*index"):
            compare_phase(phase, {engine: {"load-a1": a0} for engine in (SDL, INSTEAD)}, reference)

    def test_rejects_stale_instead_scene_even_with_fresh_load_event(self):
        phase = replace(self.phases["a1-restart"], commands=(("load-a1", "load"),))
        command = "load " + str(self.root / SLOTS[INSTEAD])
        before, stale = title_row(), title_row(2)
        event = dict(title_row(3, command), kind="event")
        fresh = title_row(4, command)
        rows = [before, stale, event, dict(fresh, command="look")]
        slot_events(phase, self.root, INSTEAD, rows, {"title": before, "load-a1": rows[-1]})
        with self.assertRaisesRegex(ValueError, "нет свежей сцены"):
            slot_events(phase, self.root, INSTEAD, rows, {"title": before, "load-a1": stale})

    def test_unexpected_native_slot(self):
        wrong = str(self.root / SLOTS[INSTEAD].with_name("save8"))
        with self.assertRaisesRegex(ValueError, "Неожиданный слот"):
            instead_slot_events([title_row(command="load " + wrong)], self.root)

    def test_missing_slot_requires_actual_step_on_the_correct_route(self):
        phase = self.phases["missing-slot"]
        expected = sorted(EXPECTED_INSTEAD_ERRORS)
        route = self.root / "missing-slot.json"
        route.write_text(json.dumps(phase.route), encoding="utf-8")
        stdout, input_log = self.root / "stdout.log", self.root / "x11-input.jsonl"
        title = dict(title_row(), step_id="title")
        screenshots = []
        for step in phase.route["steps"]:
            path = self.root / step["screenshot"]
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b"synthetic screenshot")
            screenshots.append(str(path))
        report = {"ok": False, "runtime": INSTEAD, "errors": expected, "process": {"exit_code": 0, "pid": 12},
                  "metadata": {"route_id": phase.route["id"], "route_sha256": file_sha256(route),
                               "runner_sha256": file_sha256(HERE / "run_route.py"),
                               "appdata": str(self.root / "instead-appdata")},
                  "state_records": [title], "steps": [
                      {"id": "title", "screenshot": screenshots[0], "state_trace": title},
                      {"id": "load-missing", "screenshot": screenshots[1], "state_trace": None}]}
        progress = dict(runtime=INSTEAD, completed_steps=["title", "load-missing"], total_steps=2,
                        state_records=[title], trace_errors=[item for item in expected if "команды load" in item])
        search = ["search", "--onlyvisible", "--pid", "12"]
        receipts = [dict(argv=argv, exit=code, display=":42", stdout=value)
                    for argv, code, value in ((search, 1, ""), (search, 0, "34\n"),
                    (["windowfocus", "--sync", "34"], 0, ""), (["getwindowfocus", "-f"], 0, "34\n"),
                    (["keydown", "--delay", "0", "F9"], 0, ""),
                    (["keyup", "--delay", "0", "F9"], 0, ""))]
        lines = ["[INSTEAD] starting step 1/2: title", "[INSTEAD] completed 1/2: title (1.0s)",
                 "[INSTEAD] starting step 2/2: load-missing", "[INSTEAD] completed 2/2: load-missing (1.0s)"]
        stderr = "[ERROR] Проверка INSTEAD не прошла: " + "; ".join(expected)

        def verify(**changes):
            values = dict(report=report, progress=progress, receipts=receipts, lines=lines, stderr=stderr)
            values.update(changes)
            for name in ("report", "progress"):
                path = self.root / ("route-report.json" if name == "report" else "progress.json")
                path.write_text(json.dumps(values[name]), encoding="utf-8")
            stdout.write_text("\n".join(values["lines"]) + "\n", encoding="utf-8")
            input_log.write_text("".join(json.dumps(receipt) + "\n" for receipt in values["receipts"]), encoding="utf-8")
            return reject_missing(phase, self.root, INSTEAD, [title_row()], values["stderr"],
                                  route=route, stdout=stdout, input_log=input_log)

        self.assertEqual(verify()[1]["load-missing"]["game_delivery"], "unobserved")
        for changes, message in (
            (dict(lines=lines[:-1]), "stdout"),
            (dict(report=dict(report, steps=report["steps"][:1])), "обоих шагов"),
            (dict(progress=dict(progress, completed_steps=["title"])), "progress"),
            (dict(report=dict(report, metadata=dict(report["metadata"], route_id="wrong"))), "другого движка"),
            (dict(report=dict(report, metadata=dict(report["metadata"], route_sha256="wrong"))), "маршруту и профилю"),
            (dict(receipts=receipts[:-1]), "отправки F9|отправка F9"),
            (dict(receipts=receipts[:-3] + [dict(receipts[-3], stdout="35\n")] + receipts[-2:]),
             "неверное окно"),
            (dict(receipts=receipts[:-1] + [dict(receipts[-1], exit=1)]), "отправка F9"),
            (dict(receipts=receipts[:-1] + [dict(receipts[-1], argv=["keyup", "--delay", "0", "F8"])]),
             "последовательность отправки F9"),
            (dict(stderr=stderr + "\nTimeout"), "посторонняя ошибка на stderr"),
            (dict(report=dict(report, errors=[*expected, "сбой X11"])), "посторонняя ошибка"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                verify(**changes)

    def test_absent_state_field_and_ordered_choices(self):
        row = title_row()
        row["screen_kind"] = "choices"
        row["rendered"] = "<a:act 01>Съесть врача</a>\n<a:act 02>Съесть труп</a>"
        tested = projection(row, INSTEAD)
        self.assertEqual(tested["visible"], OPTIONS)
        with self.assertRaisesRegex(ValueError, "visible"):
            equal(tested, dict(tested, visible=tuple(reversed(OPTIONS))), "choices")
        with self.assertRaisesRegex(KeyError, "guardDone"):
            projection({key: value for key, value in row.items() if key != "guardDone"}, INSTEAD)

    def test_sdl_v1_portion_and_screen(self):
        scene = {"page": TITLE, "index": 1, "screen": "choices"}
        data = f"NLBNAVIGATOR-SAVE\t1\npage\t{TITLE}\nui\tvn.portion\t1\nui\tvn.screen\tchoices\n".encode()
        prove_sdl_slot(data, scene)
        for changed in (data.replace(b"SAVE\t1", b"SAVE\t2"), data.replace(b"choices", b"page"),
                        data.replace(b"portion\t1", b"portion\t0")):
            with self.assertRaises(ValueError):
                prove_sdl_slot(changed, scene)

    def test_d1_allows_exact_preferences_and_requires_autosave_off(self):
        appdata = self.root / "instead-appdata"
        intended = appdata / "saves/instead-game-overlay"
        intended.mkdir(parents=True)
        rc = appdata / "insteadrc"
        rc.write_text("autosave = 0\n")
        (intended / "prefs").touch()
        prove_without_saves(self.root, INSTEAD, [title_row()])
        with self.assertRaisesRegex(ValueError, "записи сохранений"):
            prove_without_saves(self.root, INSTEAD, [title_row(command="save /unexpected/autosave")])
        (intended.parent / "prefs").touch()
        with self.assertRaisesRegex(ValueError, "записи сохранений"):
            prove_without_saves(self.root, INSTEAD, [])
        rc.write_text("autosave = 1\n")
        with self.assertRaisesRegex(ValueError, "autosave = 0"):
            prove_without_saves(self.root, INSTEAD, [])


@unittest.skipUnless(sys.platform.startswith("linux"), "Нужны Linux subreaper и pidfd")
class ProcessTests(unittest.TestCase):
    def check_game_reaped(self, result, pids):
        self.assertTrue(result["clean"])
        self.assertFalse(result["timed_out"])
        self.assertEqual(set(map(int, result["reaped"])), set(pids.values()))
        self.assertEqual(result["reaped"][str(pids["detached"])], -signal.SIGKILL)
        for pid in pids.values():
            self.assertFalse(Path(f"/proc/{pid}").exists(), pid)

    def check_coordinator_cancellation(self, number):
        with process_case(number.name.lower()) as root:
            args = [sys.executable, str(Path(__file__).resolve()), "--synthetic-coordinator", str(root)]
            with (root / "coordinator.log").open("xb") as log, \
                    subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"]) as other, \
                    subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT, start_new_session=True) as coordinator:
                try:
                    phase = root / "phases/corpse-baseline"
                    game_ids = {engine: wait_ready(phase / "logs" / engine / "stdout.log")
                                for engine in (SDL, INSTEAD)}
                    self.assertIsNone(coordinator.poll())
                    before = time.monotonic()
                    coordinator.send_signal(number)
                    code = coordinator.wait(timeout=8)
                    elapsed = round(time.monotonic() - before, 3)
                    self.assertEqual(code, 128 + number, (root / "coordinator.log").read_text())
                    self.assertIsNone(other.poll())
                    save_fixture(root / "assertions.json", {"signal": number.name, "exit": code,
                                 "seconds_after_signal": elapsed, "limit_seconds": 8,
                                 "unrelated_pid": other.pid, "unrelated_alive": True,
                                 "owned_game_pids": game_ids})
                    summary = json.loads((root / "summary.json").read_text())
                    self.assertEqual((summary["status"], summary["cancel_signal"], summary["exit_code"], summary["ok"]),
                                     ("cancelled", number.name, code, False))
                    self.assertEqual(list(summary["phases"]), ["corpse-baseline"])
                    self.assertFalse((root / "phases/baseline").exists())
                    self.assertFalse((root / "summary.json.tmp").exists())
                    stopped = summary["phases"]["corpse-baseline"]
                    self.assertEqual(stopped["status"], "cancelled")
                    self.assertIsNone(stopped["comparator"])
                    verified = json.loads((root / "coordinator-reap.json").read_text())
                    for engine, pids in game_ids.items():
                        process = stopped["engines"][engine]["process"]
                        self.assertTrue(process["cancelled"])
                        self.assertEqual(process["cancel_signal"], number.name)
                        self.assertEqual(process["monitor_exit"], 0)
                        self.assertEqual(verified[engine], {"pid": process["monitor_pid"], "waitpid": "ECHILD"})
                        self.assertFalse(Path(f"/proc/{process['monitor_pid']}").exists())
                        self.assertTrue(all(entry["pid"] in pids.values() for entry in process["signals"]))
                        self.check_game_reaped(process, pids)
                    self.assertEqual((phase / SDL / "state-log.jsonl").read_bytes(), b'{"synthetic_partial":true}\n')
                    self.assertEqual((phase / INSTEAD / "instead-state.incomplete.tsv").read_text(), TSV_HEADER + "1")
                finally:
                    if coordinator.poll() is None:
                        coordinator.send_signal(signal.SIGTERM)
                    if other.poll() is None:
                        other.terminate()

    def test_sigint_cancels_both_engines_and_reaps_monitors(self):
        self.check_coordinator_cancellation(signal.SIGINT)

    def test_sigterm_cancels_both_engines_and_reaps_monitors(self):
        self.check_coordinator_cancellation(signal.SIGTERM)

    def test_supervise_cleans_game_tree_if_wait_raises_after_popen(self):
        with process_case("wait-exception") as root:
            command = [sys.executable, "-c", DETACHED_GAME]
            save_fixture(root / "command.json", command)
            # Отдельный процесс делает subreaper локальным для этой проверки.
            with (root / "driver.log").open("xb") as output:
                worker = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                                         "--synthetic-exception", str(root)],
                                        stdout=output, stderr=subprocess.STDOUT, timeout=12)
            self.assertEqual(worker.returncode, 0, (root / "driver.log").read_text())
            result = json.loads((root / "process.json").read_text())
            self.assertEqual(result["supervisor_error"], "RuntimeError: синтетическая ошибка после Popen")
            self.assertFalse(result["cancelled"])
            self.check_game_reaped(result, wait_ready(root / "stdout.log"))
            with self.assertRaisesRegex(ValueError, "Ошибка наблюдателя"):
                strict_result(result, 0)

    @unittest.skipUnless(shutil.which("dbus-run-session"), "Не установлен dbus-run-session")
    def test_private_bus_is_reaped_without_shared_socket(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            command = [*private_bus(root), sys.executable, "-c",
                       "import os; print(os.environ['DBUS_SESSION_BUS_ADDRESS'])"]
            result = run_command(command, root / "case", root, 5)
            strict_result(result, 0)
            address = (root / "case/stdout.log").read_text()
            self.assertIn("unix:abstract=nlb-save-load-", address)
            self.assertEqual(len(result["reaped"]), 2)

    def test_timeout_and_early_exit_clean_only_owned_children(self):
        # Дочерний процесс меняет сессию и сообщает о готовности через pipe.
        # Внешний соседний процесс специально остаётся живым.
        script = """
import os, signal, sys, time
read, write = os.pipe()
if not os.fork():
    os.close(read)
    os.setsid()
    signal.signal(signal.SIGTERM, signal.SIG_IGN)
    os.write(write, b'x')
    os.close(write)
    time.sleep(30)
    os._exit(0)
os.close(write)
os.read(read, 1)
if sys.argv[1] == 'timeout':
    time.sleep(30)
"""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp).resolve()
            other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
            try:
                for mode in ("timeout", "orphan"):
                    with self.subTest(mode=mode):
                        result = run_command([sys.executable, "-c", script, mode], root / mode, root, 1)
                        self.assertTrue(result["clean"])
                        self.assertEqual(result["timed_out"], mode == "timeout")
                        self.assertEqual(result["leftover"], mode == "orphan")
                        self.assertEqual(len(result["reaped"]), 2)
                        self.assertIn(-9, result["reaped"].values())
                        self.assertTrue(all(entry["pid"] != other.pid for entry in result["signals"]))
                        self.assertIsNone(other.poll())
            finally:
                other.terminate()
                other.wait(timeout=5)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--synthetic-coordinator"]:
        sys.exit(synthetic_coordinator(Path(sys.argv[2])))
    if sys.argv[1:2] == ["--synthetic-exception"]:
        root = Path(sys.argv[2])

        def fail_after_game_starts(*_args):
            wait_ready(root / "stdout.log")
            raise RuntimeError("синтетическая ошибка после Popen")

        with patch("save_load_process.wait_game", fail_after_game_starts):
            result = supervise(root, 25, json.loads((root / "command.json").read_text()))
        save_fixture(root / "process.json", result)
        sys.exit(0)
    unittest.main()
