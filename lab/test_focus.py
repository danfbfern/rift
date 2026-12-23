import json
import unittest
from unittest.mock import patch

import focus


@patch.object(focus.shutil, "which", return_value="/test/riftx")
class FocusTests(unittest.TestCase):
    def config(self, native):
        layout, keys = {}, []
        for path, value in focus.settings(native).items():
            if path.startswith("keys."):
                keys.append([{"key_code": "Arrow" + path.split()[-1], "modifiers": 252}, value])
            else:
                layout[path.split(".")[-1]] = value
        return {"settings": {"layout": layout}, "keys": keys}

    def test_existing_mode_is_idempotent(self, which):
        for native in (True, False):
            with patch.object(focus.sp, "check_output", return_value=json.dumps(self.config(native))), \
                 patch.object(focus.sp, "run") as run:
                focus.configure(native)
                run.assert_not_called()

    def test_custom_keys_are_left_alone(self, which):
        config = self.config(False)
        config["keys"][0][1] = {"exec": "other"}
        with patch.object(focus.sp, "check_output", return_value=json.dumps(config)), \
             patch.object(focus.sp, "run") as run, self.assertRaises(RuntimeError):
            focus.configure(True)
        run.assert_not_called()

    def test_failed_apply_reverts_only_attempted_keys(self, which):
        with patch.object(focus, "read_mode", return_value=False), \
             patch.object(focus.sp, "run", side_effect=[None, RuntimeError, None, None]) as run, \
             self.assertRaises(RuntimeError):
            focus.configure(True)
        keys = [args[0][0][-2:] for args in run.call_args_list]
        self.assertEqual(keys, [
            ["settings.layout.focus_include_floating", "true"],
            ["settings.layout.focus_lock_fullscreen", "true"],
            ["settings.layout.focus_lock_fullscreen", "false"],
            ["settings.layout.focus_include_floating", "false"],
        ])


if __name__ == "__main__":
    unittest.main()
