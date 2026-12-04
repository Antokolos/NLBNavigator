import hashlib
from importlib.util import find_spec
import json
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import run_route
from instead_x11 import (CURRENT_DIAGNOSTICS, Diagnostics, check_bounds, openbox_command,
                         openbox_window, run_command, wait_openbox)


def event(seq, kind="scene", command="click true,1,960,540"):
    return {"seq": seq, "kind": kind, "command": command, "rendered": "Текст"}


needs_pillow = unittest.skipUnless(find_spec("PIL") is not None, "Для реального PNG нужен Pillow")


@unittest.skipIf(sys.platform == "win32", "Проверки Linux/X11")
class CaptureTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)
        self.target = self.directory / "frame.png"
        self.root_frame = self.directory / "frame.png.root.png"
        self.bounds = (24, "21", 0, 0, 6, 4)
        self.diagnostics = Diagnostics(self.directory)
        token = CURRENT_DIAGNOSTICS.set(self.diagnostics)
        self.addCleanup(CURRENT_DIAGNOSTICS.reset, token)

    def png(self):
        from PIL import Image

        frame = Image.new("RGB", (6, 4))
        frame.putdata([(x * 10, x % 3, 255 - x) for x in range(24)])
        frame.save(self.root_frame)
        return hashlib.sha256(frame.tobytes()).hexdigest()

    def capture(self, rc=0):
        result = subprocess.CompletedProcess([], rc, stdout="вывод", stderr="ошибка" if rc else "")
        data = self.root_frame.read_bytes() if self.root_frame.exists() else None
        if data is not None:
            self.root_frame.unlink()

        def invoke(*_args):
            if data is not None:
                self.root_frame.write_bytes(data)
            return result

        with patch("run_route.run_command", side_effect=invoke) as command:
            run_route.capture_root(self.target, self.bounds)
        return command

    @needs_pillow
    def test_import_options_and_lossless_crop(self):
        from PIL import Image

        expected = self.png()
        command = self.capture()
        command.assert_called_once_with(
            ["timeout", "--kill-after=1s", "5s", "import", "-window", "root",
             "-define", "png:compression-level=1", str(self.root_frame)], 7)
        with Image.open(self.target) as image:
            self.assertEqual(hashlib.sha256(image.tobytes()).hexdigest(), expected)
        self.assertFalse(self.root_frame.exists())
        entry = json.loads((self.directory / "x11-diagnostics.jsonl").read_text())
        self.assertEqual(entry["root_size"], [6, 4])
        self.assertGreater(entry["bytes"], 0)

    def test_failures_by_return_code(self):
        with patch("run_route.image_api", return_value=(None, None, None)):
            for rc in (1, 124, 137):
                with self.subTest(rc=rc), self.assertRaisesRegex(RuntimeError, f"(?s)код {rc}.*ошибка"):
                    self.capture(rc)
        self.assertFalse(self.target.exists())

    def test_missing_or_empty_capture(self):
        with patch("run_route.image_api", return_value=(None, None, None)):
            with self.assertRaisesRegex(RuntimeError, "не создал непустой PNG"):
                self.capture()
            self.root_frame.touch()
            with self.assertRaisesRegex(RuntimeError, "не создал непустой PNG"):
                self.capture()

    @needs_pillow
    def test_truncated_and_damaged_png(self):
        for damage in (lambda data: data[:len(data) // 2], lambda data: b"broken" + data):
            self.png()
            self.root_frame.write_bytes(damage(self.root_frame.read_bytes()))
            with self.subTest(damage=damage), self.assertRaises((OSError, SyntaxError, ValueError)):
                self.capture()
            self.assertFalse(self.target.exists())
            self.assertTrue(self.root_frame.exists())

    def test_bounds_reject_overflow_and_empty_area(self):
        for bounds in ((1, 1, 6, 4), (-1, 0, 6, 4), (0, 0, 6, 5), (0, 0, 0, 4)):
            with self.subTest(bounds=bounds), self.assertRaisesRegex(RuntimeError, "выходит за границы"):
                check_bounds(bounds, (6, 4))

    @needs_pillow
    def test_rejects_outside_root_before_crop(self):
        self.png()
        self.bounds = (24, "21", 1, 1, 6, 4)
        with self.assertRaisesRegex(RuntimeError, "выходит за границы"):
            self.capture()
        self.assertFalse(self.target.exists())

    def test_render_readiness_rejects_stale_busy_and_partial_lines(self):
        marker = self.directory / "readiness.tsv"
        for rows in ("2\tready\n", "3\tbusy\n", "3\tready"):
            marker.write_text(rows, encoding="ascii")
            with self.subTest(rows=rows), self.assertRaisesRegex(RuntimeError, "seq=3"):
                run_route.wait_instead_render_ready(marker, [event(3)], timeout=0)
        marker.write_text("3\tbusy\n3\tready\n", encoding="ascii")
        run_route.wait_instead_render_ready(marker, [event(3)], timeout=0)

    def test_openbox_distinguishes_stale_root_property_from_live_manager(self):
        marker = "_NET_SUPPORTING_WM_CHECK(WINDOW): window id # 0x20011f\n"
        root = subprocess.CompletedProcess([], 0, stdout=marker, stderr="")
        stale = subprocess.CompletedProcess([], 1, stdout="", stderr="X Error: BadWindow")
        live = subprocess.CompletedProcess([], 0, stdout=marker + '_NET_WM_NAME(UTF8_STRING) = "Openbox"\n',
                                           stderr="")
        inaccessible = subprocess.CompletedProcess([], 1, stdout="", stderr="unable to open display")
        for response, expected in ((stale, None), (live, "0x20011f")):
            with self.subTest(expected=expected), patch("run_route.run_command", side_effect=[root, response]) as command:
                self.assertEqual(openbox_window(command), expected)
        with patch("run_route.run_command", side_effect=[root, inaccessible]) as command, \
             self.assertRaisesRegex(RuntimeError, "unable to open display"):
            openbox_window(command)

    def test_outer_timeout_keeps_both_streams_and_original_exception(self):
        error = subprocess.TimeoutExpired(["import"], 7, output=b"out", stderr=b"err")
        with patch("instead_x11.subprocess.run", side_effect=error), self.assertRaises(subprocess.TimeoutExpired) as caught:
            run_command(["import"], 7)
        self.assertIs(caught.exception, error)
        entry = json.loads((self.directory / "x11-diagnostics.jsonl").read_text())
        self.assertEqual((entry["rc"], entry["timeout_s"], entry["stdout"], entry["stderr"]),
                         (None, 7, "out", "err"))

    def test_player_waits_past_ewmh_until_openbox_startup_marker(self):
        game = self.directory / "game"
        game.mkdir()
        (game / "main.lua").touch()
        (game / "module_ru.lua").touch()
        theme = self.directory / "theme"
        theme.mkdir()
        (theme / "theme.ini").touch()
        output = self.directory / "output"
        runner = SimpleNamespace(game=game, base_theme=theme, instead_seed_save=None,
                                 instead_binary=sys.executable)
        marker = output / "instead-home" / ".openbox-started"
        wm = SimpleNamespace(pid=123, returncode=None, poll=lambda: None)
        started = RuntimeError("Проверочный запуск игры")

        def spawn(argv, *, cwd=None, **kwargs):
            if cwd is None:
                return wm
            self.assertTrue(marker.is_file(), "Игра запущена после EWMH без startup-маркера Openbox")
            self.assertEqual(marker.parent.stat().st_mode & 0o777, 0o700)
            raise started

        with patch("run_route.subprocess.Popen", side_effect=spawn), \
             patch("run_route.root_window", return_value=(1920, 1080)), \
             patch("run_route.openbox_window", return_value=None), \
             patch("instead_x11.openbox_window", return_value="0x2"), \
             patch("instead_x11.time.sleep", side_effect=lambda _: marker.touch(exist_ok=False)), \
             patch("run_route.stop_process_group"), self.assertRaises(RuntimeError) as caught:
            run_route.run_instead(runner, {"steps": []}, output)
        self.assertIs(caught.exception, started)

    def test_failure_retains_raw_tsv_when_cleanup_fails(self):
        game = self.directory / "game"
        game.mkdir()
        (game / "main.lua").touch()
        (game / "module_ru.lua").touch()
        theme = self.directory / "theme"
        theme.mkdir()
        (theme / "theme.ini").touch()
        output = self.directory / "output"
        output.mkdir()
        runner = SimpleNamespace(game=game, base_theme=theme, instead_seed_save=None,
                                 instead_binary=sys.executable)
        wm = SimpleNamespace(pid=123, returncode=0, poll=lambda: 0)
        player = SimpleNamespace(pid=124, returncode=None, poll=lambda: None)
        raw = b"# seq\tkind\n1\tscene\n"
        route = {"steps": [{"id": "title", "action": {"type": "capture"}, "screenshot": "title.png"}]}
        primary = RuntimeError("первичный отказ кадра")

        def spawn(argv, *, cwd=None, **kwargs):
            if cwd is None:
                return wm
            (cwd / ".nlb-test-trace.tsv").write_bytes(raw)
            return player

        focus = subprocess.CompletedProcess([], 0, stdout="42\n", stderr="")
        with patch("run_route.subprocess.Popen", side_effect=spawn), \
             patch("run_route.root_window", return_value=(1920, 1080)), \
             patch("run_route.openbox_window", return_value=None), \
             patch("run_route.wait_openbox", return_value="0x2"), \
             patch("run_route.find_instead_window", return_value=(1, "42", 0, 0, 1920, 1080)), \
             patch("run_route.wait_instead_render_ready"), \
             patch("run_route.run_command", return_value=focus), \
             patch("run_route.capture_root", side_effect=primary), \
             patch("run_route.stop_process_group", side_effect=[RuntimeError("вторичный отказ"), None]) as cleanup, \
             self.assertRaises(RuntimeError) as caught:
            run_route.run_instead(runner, route, output)
        self.assertIs(caught.exception, primary)
        self.assertEqual(cleanup.call_count, 2)
        self.assertEqual((output / "instead-state.tsv").read_bytes(), raw)
        failure = json.loads((output / "failure.jsonl").read_text())
        self.assertEqual((failure["phase"], failure["step"], failure["message"]),
                         ("capture", "title", str(primary)))
        self.assertEqual(failure["cleanup_errors"], ["player: вторичный отказ"])


@unittest.skipIf(sys.platform == "win32", "Проверки Linux/X11")
class OpenboxReadinessTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="Openbox 'профиль' ")
        self.addCleanup(directory.cleanup)
        self.home = Path(directory.name)
        self.marker = self.home / ".openbox-started"
        self.config = self.home / "openbox.xml"
        self.process = SimpleNamespace(returncode=17, poll=Mock(return_value=None))
        self.now = 0.0
        clock = patch("instead_x11.time", SimpleNamespace(monotonic=lambda: self.now,
                                                          sleep=self.advance))
        clock.start()
        self.addCleanup(clock.stop)

    def advance(self, seconds):
        self.now += seconds

    def test_startup_command_quotes_path_as_one_argument(self):
        command = openbox_command(self.config, self.marker)
        self.assertEqual(command[:-1], ["openbox", "--sm-disable", "--config-file", str(self.config),
                                        "--startup"])
        startup = shlex.split(command[-1])
        self.assertEqual(startup, ["touch", "--", str(self.marker)])
        self.assertFalse(self.marker.exists())
        subprocess.run(startup, check=True)
        self.assertTrue(self.marker.is_file())

    def test_refuses_stale_marker_and_dangling_symlink_before_launch(self):
        self.marker.touch()
        with self.assertRaisesRegex(RuntimeError, "Startup-маркер Openbox уже существует"):
            openbox_command(self.config, self.marker)
        self.marker.unlink()
        target = self.home / "missing"
        self.marker.symlink_to(target)
        with self.assertRaisesRegex(RuntimeError, "Startup-маркер Openbox уже существует"):
            openbox_command(self.config, self.marker)
        self.assertFalse(target.exists())

    def test_rejects_symlink_created_during_startup(self):
        target = self.home / "target"
        target.touch()
        self.marker.symlink_to(target)
        with patch("instead_x11.openbox_window", return_value="0x2"), \
             self.assertRaisesRegex(RuntimeError, "Некорректный startup-маркер"):
            wait_openbox(self.process, Mock(), startup_marker=self.marker)

    def test_reports_missing_ewmh_when_marker_arrives_first(self):
        self.marker.touch()
        with patch("instead_x11.openbox_window", return_value=None), \
             self.assertRaisesRegex(RuntimeError, "не опубликовал EWMH-маркер"):
            wait_openbox(self.process, Mock(), startup_marker=self.marker, timeout=0.125)
        self.assertEqual(self.now, 0.125)

    def test_reports_missing_startup_marker_when_ewmh_is_ready(self):
        with patch("instead_x11.openbox_window", return_value="0x2"), \
             self.assertRaisesRegex(RuntimeError, "не создал startup-маркер"):
            wait_openbox(self.process, Mock(), startup_marker=self.marker, timeout=0.125)
        self.assertEqual(self.now, 0.125)

    def test_detects_process_exit_after_checking_ewmh_and_marker(self):
        self.marker.touch()
        self.process.poll.side_effect = [None, 17]
        with patch("instead_x11.openbox_window", return_value="0x2"), \
             self.assertRaisesRegex(RuntimeError, "Openbox завершился при запуске с кодом 17"):
            wait_openbox(self.process, Mock(), startup_marker=self.marker)

    def test_second_xprop_uses_remaining_shared_deadline(self):
        budgets = []

        def command(argv, timeout):
            budgets.append(timeout)
            if argv[1] == "-root":
                self.advance(2.75)
                return subprocess.CompletedProcess(argv, 0, "window id # 0x2", "")
            self.advance(timeout)
            raise subprocess.TimeoutExpired(argv, timeout)

        with self.assertRaisesRegex(RuntimeError, "EWMH-маркер: истёк срок команды X11"):
            wait_openbox(self.process, command, startup_marker=self.marker)
        self.assertEqual(budgets, [3, 2.25])
        self.assertEqual(self.now, 5)

    def test_does_not_start_second_xprop_after_deadline(self):
        def command(argv, timeout):
            self.advance(5)
            return subprocess.CompletedProcess(argv, 0, "window id # 0x2", "")

        probe = Mock(side_effect=command)
        with self.assertRaisesRegex(RuntimeError, "истёк срок команды X11"):
            wait_openbox(self.process, probe, startup_marker=self.marker)
        probe.assert_called_once_with(["xprop", "-root", "_NET_SUPPORTING_WM_CHECK"], 3)


class AdvanceTests(unittest.TestCase):
    def setUp(self):
        self.action = {"type": "advance", "x_ratio": 0.5, "y_ratio": 0.5, "clicks": {"instead": 2}}
        self.trace = Path("test.tsv")
        self.before = [event(1)]

    def test_requires_fresh_click_scene(self):
        non_confirming = [*self.before, event(2, "fmt"), event(3, command="save /tmp/autosave"),
                          event(4, "event"), event(5, command="click false,1,960,540"),
                          event(6, command="look"), event(7, command="click true,2,960,540")]
        with patch("run_route.read_instead_trace", return_value=non_confirming):
            self.assertIsNone(run_route.wait_instead_input_scene(self.action, self.trace, self.before, timeout=0)[0])
        after = [*non_confirming, event(8)]
        with patch("run_route.read_instead_trace", return_value=after):
            self.assertEqual(run_route.wait_instead_input_scene(self.action, self.trace, self.before, timeout=0),
                             (event(8), after))

    def test_rejects_rewritten_prefix_and_nonmonotonic_seq(self):
        for trace in ([event(1, command="look"), event(2)], [*self.before, event(1)]):
            with self.subTest(trace=trace), patch("run_route.read_instead_trace", return_value=trace), \
                 self.assertRaisesRegex(RuntimeError, "непрерывность"):
                run_route.wait_instead_input_scene(self.action, self.trace, self.before, timeout=0)

    def test_one_send_per_confirmation_with_no_retry_on_timeout(self):
        events = [*self.before, event(2)]
        with patch("run_route.read_instead_trace", side_effect=[self.before, events]), \
             patch("run_route.execute_instead_action") as send, \
             patch("run_route.wait_instead_input_scene", side_effect=[(event(2), events), (None, events)]) as wait, \
             patch("run_route.time.sleep"), self.assertRaisesRegex(RuntimeError, "после щелчка 2"):
            run_route.execute_instead_advance(self.action, None, self.trace, self.before)
        self.assertEqual(send.call_count, 2)
        self.assertEqual(wait.call_count, 2)
        self.assertEqual(wait.call_args.args[-1], events)

    def test_key_release_follows_scene_and_occurs_on_timeout(self):
        action = {"type": "key", "key": "space"}
        scene = event(2, command="user_kbd")
        response = subprocess.CompletedProcess([], 0, stdout="", stderr="")
        for confirmation in (scene, None):
            commands = unittest.mock.Mock(return_value=response)

            def wait(*args):
                self.assertEqual(commands.call_count, 1)
                self.assertEqual(commands.call_args.args[0][4], "keydown")
                return confirmation, [*self.before, scene]

            with self.subTest(scene=confirmation), patch("run_route.run_command", commands), \
                 patch("run_route.wait_instead_input_scene", side_effect=wait):
                if confirmation:
                    self.assertEqual(run_route.execute_instead_key_press(action, self.trace, self.before)[0], scene)
                else:
                    with self.assertRaisesRegex(RuntimeError, "нет подтверждённой сцены"):
                        run_route.execute_instead_key_press(action, self.trace, self.before)
            self.assertEqual([c.args[0][4] for c in commands.call_args_list], ["keydown", "keyup"])

    def test_zero_clicks_leave_trace_and_input_untouched(self):
        with patch("run_route.read_instead_trace") as read, patch("run_route.execute_instead_action") as send:
            run_route.execute_instead_advance(dict(self.action, clicks={"instead": 0}),
                                              None, self.trace, self.before)
        read.assert_not_called()
        send.assert_not_called()
