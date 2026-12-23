import unittest
from unittest.mock import patch, call
import manager as m


class ManagerTests(unittest.TestCase):
    @patch.object(m.sys.stdin, "isatty", return_value=True)
    @patch.object(m, "describe", side_effect=lambda name: name)
    def test_choose(self, describe, tty):
        for old, answer, expected in [
            ("lab", "", None), ("brew", "n", None), ("lab", "yes", "brew"),
            ("brew", "Y", "lab"), (None, "", None), (None, "brew", "brew"),
        ]:
            with self.subTest(old=old, answer=answer), patch("builtins.input", return_value=answer):
                self.assertEqual(m.choose(old), expected)

    def test_noninteractive_requires_target(self):
        with patch.object(m.sys.stdin, "isatty", return_value=False), self.assertRaises(RuntimeError):
            m.choose("lab")

    def test_cancel_does_not_switch(self):
        with patch.object(m.sys, "argv", ["manager", "switch"]), patch.object(m, "choose", return_value=None), \
             patch.object(m, "running", return_value="lab"), patch.object(m, "describe"), \
             patch.object(m.shutil, "which", return_value="rift-cli"), patch.object(m, "switch") as switch, \
             patch("builtins.print"):
            m.main()
            switch.assert_not_called()

    def test_helpers_do_not_count(self):
        path = str(m.BREW / "Contents/MacOS/rift")
        lines = [path, path+" --recover-windows 123", path+" --settings"]
        with patch.object(m.sp, "check_output", return_value="\n".join(lines)):
            self.assertEqual(m.running(), "brew")
        lines.append(str(m.LAB / "Contents/MacOS/RiftLab")+" --restore")
        with patch.object(m.sp, "check_output", return_value="\n".join(lines)):
            with self.assertRaises(RuntimeError):
                m.running()

    def test_idempotent(self):
        with patch.object(m, "ready", return_value=True), patch.object(m, "launch") as launch:
            m.switch("lab", "lab")
            launch.assert_not_called()

    def test_no_launch_on_failed_shutdown(self):
        with patch.object(m, "running", return_value="brew"), patch.object(m, "query", return_value=[1]), \
             patch.object(m, "preflight"), patch.object(m.sp, "Popen"), patch.object(m.time, "sleep"), \
             patch.object(m, "launch") as launch:
            with self.assertRaises(RuntimeError):
                m.switch("brew", "lab")
            launch.assert_not_called()

    def test_denied_preflight_leaves_brew_running(self):
        with patch.object(m, "preflight", side_effect=RuntimeError), patch.object(m.sp, "Popen") as run:
            with self.assertRaises(RuntimeError):
                m.switch("brew", "lab")
            run.assert_not_called()

    def test_failed_launch_restores_brew(self):
        with patch.object(m, "running", side_effect=["brew", None, None, None]), \
             patch.object(m, "query", side_effect=[[1], None]), patch.object(m, "preflight"), \
             patch.object(m.sp, "Popen"), patch.object(m.shutil, "copy2"), patch.object(m, "SAVE") as save, \
             patch.object(m, "launch", side_effect=[RuntimeError, None]) as launch:
            save.exists.side_effect = [False, True]
            with self.assertRaises(RuntimeError):
                m.switch("brew", "lab")
            self.assertEqual(launch.call_args_list, [call("lab"), call("brew")])


if __name__ == "__main__":
    unittest.main()
