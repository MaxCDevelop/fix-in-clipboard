import os
import signal
import subprocess
import sys
import unittest
from pathlib import Path

from fix_in_clipboard import app
from tests.support import openai_config, openai_reply, with_server, with_workspace

REFUSED = 2
ROOT = Path(__file__).resolve().parent.parent

HOLD_LOCK = """
import sys
from pathlib import Path
from fix_in_clipboard.lock import Lock
lock = Lock(Path(sys.argv[1]))
assert lock.acquire()
print("held", flush=True)
sys.stdin.read()
"""


class LockTest(unittest.TestCase):
    def setUp(self) -> None:
        self.server = with_server(self, openai_reply("My text."))
        self.ws = with_workspace(self, "my text")
        self.ws.write_config(openai_config(self.server.url))

    def hold_lock_in_other_process(self) -> subprocess.Popen[str]:
        proc = subprocess.Popen(
            [sys.executable, "-c", HOLD_LOCK, str(self.ws.runtime_dir)],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
            env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        )
        self.addCleanup(lambda: (proc.kill(), proc.wait(), proc.stdin and proc.stdin.close(),
                                 proc.stdout and proc.stdout.close()))
        assert proc.stdout is not None
        self.assertEqual(proc.stdout.readline().strip(), "held")
        return proc

    def test_run_is_refused_while_another_run_or_undo_holds_the_lock(self) -> None:
        self.hold_lock_in_other_process()

        code = app.run("fix", self.ws.environment())

        self.assertEqual(code, REFUSED)
        self.assertEqual(self.ws.clipboard.writes, [])
        self.assertEqual(self.server.requests, [])
        self.assertIn("busy", self.ws.notifier.text.lower())

    def test_refused_run_leaves_originals_untouched(self) -> None:
        self.assertEqual(app.run("fix", self.ws.environment()), 0)
        proc = self.hold_lock_in_other_process()
        self.ws.clipboard.copy("something else")

        self.assertEqual(app.run("fix", self.ws.environment()), REFUSED)

        proc.kill()
        proc.wait()
        self.ws.clipboard.copy("My text.")
        self.assertEqual(app.undo(self.ws.environment()), 0)
        self.assertEqual(self.ws.clipboard.text, "my text")

    def test_undo_is_refused_while_the_lock_is_held(self) -> None:
        self.assertEqual(app.run("fix", self.ws.environment()), 0)
        self.hold_lock_in_other_process()

        code = app.undo(self.ws.environment())

        self.assertEqual(code, REFUSED)
        self.assertEqual(self.ws.clipboard.text, "My text.")
        self.assertIn("busy", self.ws.notifier.text.lower())

    def test_lock_left_by_a_killed_process_does_not_block_the_next_run(self) -> None:
        proc = self.hold_lock_in_other_process()
        proc.send_signal(signal.SIGKILL)
        proc.wait()

        self.assertEqual(app.run("fix", self.ws.environment()), 0)
        self.assertEqual(self.ws.clipboard.text, "My text.")

    def test_lock_is_released_after_a_run(self) -> None:
        self.assertEqual(app.run("fix", self.ws.environment()), 0)
        self.ws.clipboard.copy("again")
        self.assertEqual(app.run("fix", self.ws.environment()), 0)

    def test_configuration_error_is_reported_before_the_lock(self) -> None:
        self.hold_lock_in_other_process()
        self.ws.write_config("[provider]\n")

        code = app.run("fix", self.ws.environment())

        self.assertEqual(code, 1)
        self.assertIn("provider.kind", self.ws.notifier.text)


if __name__ == "__main__":
    unittest.main()
