import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
from tempfile import TemporaryDirectory
import threading
import unittest
from unittest.mock import patch

from ci.check_xvfb_transport import STDERR, STDOUT, verify_transport
from ci.save_load_results import PREFLIGHT, package
from save_load_process import Cancellation, run_command
from save_load_semantics import (ENGINES, EXPECTED_INSTEAD_ERRORS, INSTEAD, MISSING, SDL,
                                 TRACE_COLUMNS, verify_phase)
from wolfman_save_load_cases import build_phases

WRAPPER = Path(__file__).resolve().parent / "ci/xvfb-run-transport.sh"
ARGUMENTS = ("with spaces", "single' and double\" quotes", "", "$(exit 99); *")
PAYLOAD = """
import os
import sys
import time

assert sys.argv[2:] == ["with spaces", "single' and double\\\" quotes", "", "$(exit 99); *"]
assert not any(os.path.lexists(f"/proc/self/fd/{fd}") for fd in (8, 9))
os.write(1, b"Wolfman Xvfb stdout\\n")
os.write(2, b"Wolfman Xvfb stderr\\n")
if sys.argv[1] == 'wait':
    time.sleep(30)
sys.exit(int(sys.argv[1]))
"""
SYNTHETIC_XVFB = """#!/bin/sh
set -eu
[ "$1" = -a ] && [ "$2" = -n ] && [ "$3" = 619 ] && [ "$4" = -e ]
[ "$6" = -s ] && [ "$7" = '-screen 0 1920x1080x24 -noreset' ]
printf 'Xvfb diagnostic\\n' >>"$5"
shift 7
if [ "$1" = -- ]; then shift; fi
if [ "$NLB_TEST_MERGE" = yes ]; then
    exec "$@" 2>&1
fi
exec "$@"
"""


@unittest.skipUnless(sys.platform == "linux", "Наблюдатель использует Linux pidfd")
class TransportTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="nlb-xvfb-test-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.tools = self.root / "tools"
        self.tools.mkdir()
        self.real = self.root / "system xvfb-run"
        self.real.write_text(SYNTHETIC_XVFB, encoding="utf-8")
        self.real.chmod(0o700)
        self.wrapper = self.tools / "xvfb-run"
        shutil.copyfile(WRAPPER, self.wrapper)
        self.wrapper.chmod(0o700)
        bus = self.tools / "dbus-run-session"
        bus.write_text('#!/bin/sh\nshift 2\nexec "$@"\n', encoding="utf-8")
        bus.chmod(0o700)

    def run_transport(self, log, mode, *, merge="yes", timeout=5, cancellation=None):
        with patch.dict(os.environ, NLB_CI_XVFB_RUN=str(self.real), NLB_TEST_MERGE=merge):
            process = run_command([sys.executable, "-c", PAYLOAD, str(mode), *ARGUMENTS],
                                  log, self.root, timeout, display=619, cancellation=cancellation,
                                  path_prefix=self.tools)
        self.assertIs(process["clean"], True)
        self.assertIs(process["leftover"], False)
        self.assertEqual(process["monitor_exit"], 0)
        self.assertIsNone(process["supervisor_error"])
        self.assertTrue(process["reaped"])
        self.assertEqual((log / "stdout.log").read_bytes(), STDOUT)
        self.assertEqual((log / "stderr.log").read_bytes(), STDERR)
        self.assertEqual((log / "xvfb.log").read_bytes(), b"Xvfb diagnostic\n")
        return process

    def test_normal_and_merging_launcher_preserve_arguments_and_exit(self):
        for merge in ("no", "yes"):
            for code in (37, 1):
                with self.subTest(merge=merge, code=code):
                    log = self.root / f"{merge}-{code}"
                    process = self.run_transport(log, code, merge=merge)
                    self.assertEqual(process["exit"], code)
                    self.assertFalse(process["timed_out"] or process["cancelled"])
                    if code == 37:
                        verify_transport(log, process)

    def test_wrapper_rejects_recursive_real_path(self):
        result = subprocess.run([self.wrapper, "--", "true"], capture_output=True, timeout=5,
                                env=dict(os.environ, NLB_CI_XVFB_RUN=str(self.wrapper)))
        self.assertEqual(result.returncode, 2)
        self.assertIn("неверный путь", result.stderr.decode("utf-8"))

    def test_timeout_reaps_processes(self):
        process = self.run_transport(self.root / "timeout", "wait", timeout=2)
        self.assertTrue(process["timed_out"])
        self.assertFalse(process["cancelled"])
        self.assertTrue(process["signals"])

    def test_cancel_reaps_processes(self):
        log = self.root / "cancelled"
        cancellation = Cancellation()
        stop = threading.Event()

        def cancel_after_output():
            while not stop.wait(0.02):
                stdout, stderr = log / "stdout.log", log / "stderr.log"
                if stdout.is_file() and stderr.is_file() and stdout.stat().st_size and stderr.stat().st_size:
                    cancellation.request(signal.SIGTERM)
                    return

        worker = threading.Thread(target=cancel_after_output)
        worker.start()
        try:
            process = self.run_transport(log, "wait", cancellation=cancellation)
        finally:
            stop.set()
            worker.join()
        self.assertTrue(process["cancelled"])
        self.assertFalse(process["timed_out"])
        self.assertEqual(process["cancel_signal"], "SIGTERM")
        self.assertTrue(process["signals"])

    def test_preflight_rejects_extra_output_and_packs_primary_logs(self):
        log = self.root / PREFLIGHT
        process = self.run_transport(log, 37)
        (log / "monitor.json").write_text(json.dumps(process), encoding="utf-8")
        for filename, data in (("stdout.log", STDOUT), ("stderr.log", STDERR)):
            with self.subTest(filename=filename):
                (log / filename).write_bytes(data + b"\n")
                with self.assertRaisesRegex(ValueError, filename):
                    verify_transport(log, process)
                (log / filename).write_bytes(data)
        (log / "stdout.log").write_bytes(STDOUT + STDERR)
        (log / "stderr.log").write_bytes(b"")
        with self.assertRaisesRegex(ValueError, "stdout.log"):
            verify_transport(log, process)
        destination = self.root / "package"
        package(self.root / "no-result", self.root / "launch", destination, self.root / "player", {})
        for filename in ("command.json", "process.json", "monitor.json", "stdout.log", "stderr.log",
                         "supervisor.log", "xvfb.log"):
            self.assertEqual((destination / PREFLIGHT / filename).read_bytes(), (log / filename).read_bytes())

    def test_preflight_requires_exit_and_cleanup(self):
        log = self.root / "invalid-process"
        process = self.run_transport(log, 37)
        for field, value in (("exit", 1), ("monitor_exit", 1), ("clean", False), ("leftover", True),
                             ("timed_out", True), ("cancelled", True), ("supervisor_error", "unexpected")):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "неподтверждённый исход"):
                verify_transport(log, dict(process, **{field: value}))


class MissingSlotTransportTests(unittest.TestCase):
    def test_rejects_diagnostics_in_wrong_stream_extra_errors_and_wrong_exit(self):
        phase, = (phase for phase in build_phases() if phase.empty_slot)
        errors = sorted(EXPECTED_INSTEAD_ERRORS)
        with TemporaryDirectory() as directory:
            output = Path(directory)
            frames = phase.route["steps"]
            entries = [("", True), (f"settle:{frames[0]['settle_ms']}", True),
                       (f"shot:{output / frames[0]['screenshot']}", True), ("key:f9", True),
                       ("menu:1", False), (f"settle:{frames[1]['settle_ms']}", True),
                       (f"shot:{output / frames[1]['screenshot']}", True)]
            (output / "state-log.jsonl").write_text("".join(
                json.dumps(dict(schema=1, index=index, command=command, ok=ok)) + "\n"
                for index, (command, ok) in enumerate(entries)), encoding="utf-8")
            record = dict(seq="1", kind="scene", portion_index="0", portion_count="1", more="false",
                          end_screen="false")
            (output / "instead-state.tsv").write_text(
                "# " + "\t".join(TRACE_COLUMNS) + "\n" + "\t".join(record.get(key, "") for key in TRACE_COLUMNS)
                + "\n", encoding="utf-8")
            (output / "route-report.json").write_text(json.dumps(dict(
                ok=False, runtime=INSTEAD, metadata={"route_id": phase.route["id"]},
                process={"exit_code": 0, "pid": 1}, errors=errors)), encoding="utf-8")

            stdout = output / "stdout.log"
            stderr = output / "stderr.log"
            for engine in ENGINES:
                expected, rejection = (
                    (f"[ERROR] nlb_sdl: {MISSING}: не выполнено: menu:1", "SDL: посторонняя ошибка раннера")
                    if engine == SDL else
                    ("[ERROR] Проверка INSTEAD не прошла: " + "; ".join(errors), "INSTEAD: посторонняя ошибка на stderr")
                )
                for case, out, err, exit_code, reason in (
                    ("stdout-only", expected, "", 1, rejection),
                    ("empty", "", "", 1, rejection),
                    ("foreign", "", "foreign failure", 1, rejection),
                    ("extra", "", expected + "\nforeign failure", 1, rejection),
                    ("exit-code", "", expected, 37, f"{engine}: раннер 37, ожидался 1"),
                ):
                    with self.subTest(engine=engine, case=case):
                        stdout.write_text(out, encoding="utf-8")
                        stderr.write_text(err, encoding="utf-8")
                        with self.assertRaisesRegex(ValueError, reason):
                            verify_phase(phase, engine, output, exit_code, stderr.read_text(encoding="utf-8"),
                                         stdout=stdout)
