"""Контракт переносимого пакета матрицы и сводки обязательного CI."""
import contextlib
import copy
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent / "ci"))
import report_results as report  # noqa: E402
import save_load_results as evidence  # noqa: E402
from select_routes import load_routes  # noqa: E402
from wolfman_save_load_cases import build_phases  # noqa: E402

CONTEXT = dict(run_id="42", run_attempt="1", checkout_sha="a" * 40,
               pins=evidence.PINS, player_sha256="b" * 64)
PHASES = build_phases()
PHASE_BY_ID = {phase.name: phase for phase in PHASES}


class FilesTest(unittest.TestCase):
    def setUp(self):
        initial = tempfile.TemporaryDirectory(prefix="nlb-ci-test-")
        self.addCleanup(initial.cleanup)
        self.work = Path(initial.name).resolve()

    def write(self, relative, data="fixture\n"):
        path = self.work / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")
        return path


class EvidenceTest(FilesTest):
    def inventory(self, omit=None):
        files = {Path(evidence.SUMMARY), *(Path("launch") / name for name in evidence.LAUNCH_FILES),
                 *(evidence.PREFLIGHT / name for name in evidence.PREFLIGHT_FILES)}
        for phase in PHASES:
            files.update(evidence.required_files(phase))
        contents = {path.as_posix(): evidence.sha256(self.write(path)) for path in files if path != omit}
        self.write(evidence.MANIFEST, json.dumps(dict(schema=1, context=CONTEXT, files=contents)))

    def summary(self):
        phases = {phase.name: dict(status="expected_rejection" if phase.empty_slot else "passed",
                                   engines={engine: {} for engine in evidence.ENGINES})
                  for phase in PHASES}
        return dict(schema=1, status="complete", ok=True, exit_code=0, navigator_commit=CONTEXT["checkout_sha"],
                    pins=CONTEXT["pins"], phases=phases)

    def test_package_context_and_hashes_must_match_after_download(self):
        self.inventory()
        evidence.verify_inventory(self.work, CONTEXT, PHASES)
        for key, value in (("run_attempt", "2"), ("run_id", "43"), ("checkout_sha", "c" * 40),
                           ("pins", {}), ("player_sha256", "d" * 64)):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, "другому запуску"):
                evidence.verify_inventory(self.work, dict(CONTEXT, **{key: value}), PHASES)
        self.write("launch/exit-code.txt", "tampered")
        with self.assertRaisesRegex(ValueError, "Повреждён файл"):
            evidence.verify_inventory(self.work, CONTEXT, PHASES)

    def test_missing_primary_file_cannot_be_hidden_in_manifest(self):
        self.inventory(omit=Path("phases/missing-slot/logs/instead/x11-input.jsonl"))
        with self.assertRaisesRegex(ValueError, "обязательные файлы"):
            evidence.verify_inventory(self.work, CONTEXT, PHASES)

    def test_preflight_primary_file_is_required_after_download(self):
        self.inventory(omit=evidence.PREFLIGHT / "stderr.log")
        with self.assertRaisesRegex(ValueError, "обязательные файлы"):
            evidence.verify_inventory(self.work, CONTEXT, PHASES)

    def test_missing_artifact_rejected(self):
        with self.assertRaisesRegex(ValueError, "Отсутствует манифест"):
            evidence.verify_package(self.work / "missing-artifact", CONTEXT)

    def test_exported_slot_uses_visible_safe_relative_path(self):
        phase = PHASE_BY_ID["a0-write"]
        source = self.work / "raw"
        launch = self.work / "launch"
        package = self.work / "export"
        unsafe_home = evidence.phase_dir(phase.name) / evidence.SDL
        self.write(Path("raw") / unsafe_home / evidence.SLOTS[evidence.SDL], "native slot")
        self.write(Path("raw") / unsafe_home / "nlbnavigator-home/.nlbnavigator/settings.ini", "private")
        self.write("launch/provision.log", "first error")
        evidence.package(source, launch, package, self.work / "nlb_sdl", CONTEXT)
        exported = evidence.slot_file(package / evidence.phase_dir(phase.name), evidence.SDL)
        self.assertEqual(exported.read_text(), "native slot")
        self.assertFalse(any(".nlbnavigator" in path.parts for path in package.rglob("*")))
        self.assertEqual((package / "launch/provision.log").read_text(), "first error")

    def test_phase_specification_is_independent_of_inventory(self):
        phase = PHASE_BY_ID["baseline"]
        spec = self.write("spec.json", json.dumps(phase.route))
        evidence.verify_specification(spec, phase)
        changed = copy.deepcopy(phase.route)
        changed["steps"].pop()
        self.write("spec.json", json.dumps(changed))
        with self.assertRaisesRegex(ValueError, "расходится с реестром"):
            evidence.verify_specification(spec, phase)

    def test_ending_normalizes_its_first_checkpoint_to_title(self):
        phase = PHASE_BY_ID["ending"]
        first = phase.route["steps"][0]["id"]
        self.assertNotEqual(first, "title")
        points = {step["id"]: step["id"] for step in phase.route["steps"]}
        with mock.patch.object(evidence, "projection", side_effect=lambda row, engine: row):
            states = evidence.phase_states(phase, points, evidence.INSTEAD)
        self.assertEqual(states["title"], first)
        self.assertEqual(set(states), {"title"} | {step for step, _, _ in phase.comparisons})

    def test_incomplete_or_cancelled_matrix_cannot_pass(self):
        evidence.verify_summary(self.summary(), CONTEXT, PHASES)
        for status in ("running", "cancelled"):
            with self.subTest(status=status), self.assertRaises(ValueError):
                evidence.verify_summary(dict(self.summary(), status=status), CONTEXT, PHASES)
        incomplete = self.summary()
        incomplete["phases"].pop("ending")
        with self.assertRaisesRegex(ValueError, "Неполный набор"):
            evidence.verify_summary(incomplete, CONTEXT, PHASES)
        for status in ("passed", "blocked"):
            wrong = self.summary()
            wrong["phases"]["missing-slot"]["status"] = status
            with self.assertRaisesRegex(ValueError, "Ошибочный исход"):
                evidence.verify_summary(wrong, CONTEXT, PHASES)
        duplicated = self.write("duplicates.json", '{"phases": {"baseline": {}, "baseline": {}}}')
        with self.assertRaisesRegex(ValueError, "Повторяющийся"):
            evidence.read_json(duplicated)

    def test_exit_one_requires_clean_real_process(self):
        process = dict(exit=1, clean=True, timed_out=False, cancelled=False, leftover=False,
                       cancel_signal=None, supervisor_error=None, pid=100)
        self.write("logs/process.json", json.dumps(process))
        recorded = dict(process, monitor_pid=200, monitor_exit=0)
        evidence.verify_process(self.work / "logs", recorded, 1)
        for flag, value in (("timed_out", True), ("leftover", True), ("supervisor_error", "error"), ("exit", 0)):
            with self.subTest(flag=flag):
                raw = dict(process, **{flag: value})
                self.write("logs/process.json", json.dumps(raw))
                with self.assertRaisesRegex(ValueError, "Процесс не подтверждён"):
                    evidence.verify_process(self.work / "logs", dict(raw, monitor_pid=200, monitor_exit=0), 1)

    def test_d5a_requires_exact_sdl_error_and_auxiliary_validator(self):
        phase = PHASE_BY_ID["missing-slot"]
        original = self.work / evidence.SDL
        rows = [{"command": "", "ok": True}]
        with self.assertRaisesRegex(ValueError, "посторонний отказ"):
            evidence.verify_missing(phase, self.work, original, evidence.SDL, rows,
                                    "arbitrary error", None, CONTEXT, {})

    def test_slot_graph_checks_source_before_after_copy_and_new_process(self):
        engine = evidence.INSTEAD
        phase = PHASE_BY_ID["a0-restart"]
        base = self.work / evidence.phase_dir(phase.name)
        slot = self.write(evidence.slot_file(base, engine).relative_to(self.work), "native payload")
        original = self.work / "raw"
        writer_path = original / evidence.phase_dir(phase.seed) / engine / evidence.SLOTS[engine]
        destination = original / evidence.phase_dir(phase.name) / engine / evidence.SLOTS[engine]
        source = dict(path=str(writer_path), sha256=evidence.sha256(slot), bytes=slot.stat().st_size)
        copy_record = dict(source, path=str(destination))
        result = dict(game_pid=20, transfer=dict(
            source_phase=phase.seed, engine=engine, source_before=source, source_after=source,
            destination_after=copy_record, identical=True,
        ))
        prior = {phase.seed: {"engines": {engine: {"slot": source, "game_pid": 10}}}}
        evidence.verify_slot(phase, base, original, engine, result, {}, prior)
        for changes in ({"source_phase": "cycles"}, {"engine": evidence.SDL},
                        {"source_after": dict(source, bytes=1)}, {"identical": False}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                altered = dict(result, transfer=dict(result["transfer"], **changes))
                evidence.verify_slot(phase, base, original, engine, altered, {}, prior)
        with self.assertRaisesRegex(ValueError, "нет нового процесса"):
            evidence.verify_slot(phase, base, original, engine, dict(result, game_pid=10), {}, prior)
        slot.write_text("different")
        with self.assertRaisesRegex(ValueError, "Копия слота отличается"):
            evidence.verify_slot(phase, base, original, engine, result, {}, prior)

    def test_resave_accepts_only_observation_after_write(self):
        phase = PHASE_BY_ID["resave"]
        engine = evidence.INSTEAD
        base = self.work / evidence.phase_dir(phase.name)
        slot = self.write(evidence.slot_file(base, engine).relative_to(self.work), "new contents")
        original = self.work / "raw"
        old = dict(path=str(original / evidence.phase_dir(phase.seed) / engine / evidence.SLOTS[engine]),
                   bytes=1, sha256="0" * 64)
        new = dict(path=str(original / evidence.phase_dir(phase.name) / engine / evidence.SLOTS[engine]),
                   bytes=slot.stat().st_size, sha256=evidence.sha256(slot))
        transfer = dict(source_phase=phase.seed, engine=engine, source_before=old, source_after=old,
                        destination_after=new, destination_before_write_observed=False)
        prior = {phase.seed: {"engines": {engine: {"slot": old, "game_pid": 10}}}}
        result = dict(game_pid=20, slot=new, transfer=transfer)
        evidence.verify_slot(phase, base, original, engine, result, {}, prior)
        transfer["destination_before_write_observed"] = True
        with self.assertRaisesRegex(ValueError, "Неверная наблюдаемость"):
            evidence.verify_slot(phase, base, original, engine, result, {}, prior)


class ReportTest(FilesTest):
    def args(self, **overrides):
        return SimpleNamespace(**dict(dict(
            output=self.work / "combined", routes=self.work / "routes",
            achievement=self.work / "achievement", matrix=self.work / "matrix",
            plan='{"include": []}', count="0", achievements="false", save_load="false"), **overrides))

    def test_planned_route_must_exist_and_be_catalogued(self):
        route = load_routes()[0]
        plan = {"include": [route]}
        self.assertEqual(report.expected_routes(plan, "1"), {route["id"]: route["path"]})
        for bad, count in ((plan, "2"), ({"include": [route, route]}, "2"),
                           ({"include": [dict(route, path="wrong")]}, "1")):
            with self.subTest(bad=bad, count=count), self.assertRaises(ValueError):
                report.expected_routes(bad, count)
        with self.assertRaisesRegex(ValueError, "артефакты не подтверждены"), contextlib.redirect_stdout(io.StringIO()):
            report.aggregate(self.args(plan=json.dumps(plan), count="1"), CONTEXT)
        self.assertIn("Артефакт отсутствует", (self.work / "combined/report-summary.md").read_text())

    def test_missing_matrix_does_not_publish_verified_flag(self):
        output = self.work / "github-output"
        with mock.patch.dict(os.environ, {"GITHUB_OUTPUT": str(output)}), contextlib.redirect_stdout(io.StringIO()):
            with self.assertRaisesRegex(ValueError, "артефакты не подтверждены"):
                report.aggregate(self.args(save_load="true"), CONTEXT)
        self.assertFalse(output.exists())

    def test_bad_matrix_keeps_available_diagnostics(self):
        self.write("matrix/launch/stderr.log", "first error")
        with self.assertRaises(ValueError), contextlib.redirect_stdout(io.StringIO()):
            report.aggregate(self.args(save_load="true"), CONTEXT)
        self.assertEqual((self.work / "combined/save-load/launch/stderr.log").read_text(), "first error")

    def test_incomplete_achievement_summary_fails(self):
        for cases in (report.CASES[:-1], ("award", "readback", "clean", "clean")):
            self.write("achievement-summary.json", json.dumps(
                dict(schema=1, award=report.AWARD, cases=[dict(name=case, ok=True) for case in cases])
            ))
            with self.assertRaisesRegex(ValueError, "Неполный набор"):
                report.verify_achievement(self.work, CONTEXT["checkout_sha"])

    def test_old_attempt_and_damaged_legacy_artifact_fail(self):
        path = self.write("route-report.json")
        report.stamp(self.work, "opening", CONTEXT)
        report.verify_stamp(self.work, "opening", CONTEXT)
        with self.assertRaisesRegex(ValueError, "чужой артефакт"):
            report.verify_stamp(self.work, "opening", dict(CONTEXT, run_attempt="2"))
        path.write_text("damaged")
        with self.assertRaisesRegex(ValueError, "повреждённый"):
            report.verify_stamp(self.work, "opening", CONTEXT)


if __name__ == "__main__":
    unittest.main()
