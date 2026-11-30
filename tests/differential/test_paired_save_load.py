"""Проверки плана, отказов и изоляции парного Wolfman save/load."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from graphlib import CycleError
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from check_wolfman_paired_save_load import (Matrix, owned_file, prepare_output, preserve_partial_trace,
                                          run_plan, strict_result, verify_comparator, verify_transfer)
from save_load_process import private_bus, run_command
from save_load_semantics import (EXPECTED_INSTEAD_ERRORS, INSTEAD, SDL, SLOTS, equal, instead_slot_events,
                                projection, prove_sdl_slot, prove_without_saves, raw_rows,
                                reject_missing, verify_phase)
from wolfman_save_load_cases import OPTIONS, TITLE, build_phases, ordered_phases, write_routes

HEALTHY = {"clean": True, "leftover": False, "timed_out": False, "cancelled": False, "exit": 0}
FLAGS = ("barExit", "forestExit", "wolvesTalk", "guardDone")


def title_row(seq=1, command="look"):
    return dict(kind="scene", seq=seq, command=command, page_id=TITLE, screen_kind="page",
                end_screen=False, portion_index=0, portion_count=0, more=False,
                rendered="\n", background="images/title.jpg", wolfiness="0", hp="0",
                **dict.fromkeys(FLAGS, "false"))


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
        for key, bad in (("clean", False), ("timed_out", True), ("leftover", True), ("cancelled", True)):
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
        (overlay / ".nlb-test-trace.tsv").write_bytes(b"# seq\tkind\tcommand\tend_screen\n1")
        name = preserve_partial_trace(self.root)
        self.assertEqual(Path(name).name, "instead-state.incomplete.tsv")
        self.assertEqual(Path(name).read_bytes(), b"# seq\tkind\tcommand\tend_screen\n1")
        with self.assertRaises(FileNotFoundError):
            raw_rows(self.root, INSTEAD)
        (self.root / "instead-state.tsv").write_bytes(Path(name).read_bytes())
        with self.assertRaisesRegex(ValueError, "Неполная"):
            raw_rows(self.root, INSTEAD)

    def test_unexpected_slot_and_unexpected_missing_slot_error(self):
        phase = self.phases["missing-slot"]
        wrong = str(self.root / SLOTS[INSTEAD].with_name("save8"))
        with self.assertRaisesRegex(ValueError, "Неожиданный слот"):
            instead_slot_events([title_row(command="load " + wrong)], self.root)
        expected = sorted(EXPECTED_INSTEAD_ERRORS)
        report = {"ok": False, "runtime": INSTEAD, "metadata": {"route_id": phase.route["id"]},
                  "errors": expected, "process": {"exit_code": 0, "pid": 12}}
        path = self.root / "route-report.json"
        path.write_text(json.dumps(report), encoding="utf-8")
        stderr = "[ERROR] Проверка INSTEAD не прошла: " + "; ".join(expected)
        reject_missing(phase, self.root, INSTEAD, [title_row()], stderr)
        with self.assertRaisesRegex(ValueError, "посторонняя ошибка на stderr"):
            reject_missing(phase, self.root, INSTEAD, [title_row()], stderr + "\nTimeout")
        report["errors"].append("сбой X11")
        path.write_text(json.dumps(report), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "посторонняя ошибка"):
            reject_missing(phase, self.root, INSTEAD, [title_row()], stderr)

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
    unittest.main()
