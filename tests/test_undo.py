import stat
import unittest

from fix_in_clipboard import app
from tests.support import Reply, openai_config, openai_reply, with_server, with_workspace

REFUSED = 2


class UndoTest(unittest.TestCase):
    def setUp(self) -> None:
        self.server = with_server(self, openai_reply("unused"))
        self.ws = with_workspace(self, "my text")
        self.ws.write_config(openai_config(self.server.url))

    def run_prompt(self, reply: str | Reply, prompt: str = "fix") -> int:
        self.server.replies[:] = [openai_reply(reply) if isinstance(reply, str) else reply]
        return app.run(prompt, self.ws.environment())

    def undo(self) -> int:
        return app.undo(self.ws.environment())

    def test_undo_steps_back_through_each_successful_run(self) -> None:
        self.assertEqual(self.run_prompt("My text.", "fix"), 0)
        self.assertEqual(self.run_prompt("Mein Text.", "translate"), 0)

        self.assertEqual(self.undo(), 0)
        self.assertEqual(self.ws.clipboard.text, "My text.")
        self.assertEqual(self.undo(), 0)
        self.assertEqual(self.ws.clipboard.text, "my text")
        self.assertEqual(self.undo(), REFUSED)
        self.assertEqual(self.ws.clipboard.text, "my text")
        self.assertIn("nothing to undo", self.ws.notifier.text.lower())

    def test_undo_without_originals_is_refused(self) -> None:
        self.assertEqual(self.undo(), REFUSED)
        self.assertEqual(self.ws.clipboard.writes, [])
        self.assertIn("nothing to undo", self.ws.notifier.text.lower())

    def test_undo_after_copying_something_else_is_refused_and_clears_originals(self) -> None:
        self.run_prompt("My text.")
        self.ws.clipboard.copy("something unrelated")

        self.assertEqual(self.undo(), REFUSED)
        self.assertEqual(self.ws.clipboard.text, "something unrelated")

        # The Originals are gone even if the reply is copied again.
        self.ws.clipboard.copy("My text.")
        self.assertEqual(self.undo(), REFUSED)
        self.assertEqual(self.ws.clipboard.text, "My text.")

    def test_run_on_newly_copied_text_clears_the_old_originals(self) -> None:
        self.run_prompt("My text.")
        self.ws.clipboard.copy("other text")
        self.run_prompt("Other text.")

        self.assertEqual(self.undo(), 0)
        self.assertEqual(self.ws.clipboard.text, "other text")
        self.assertEqual(self.undo(), REFUSED)
        self.assertEqual(self.ws.clipboard.text, "other text")

    def test_failed_run_keeps_earlier_originals(self) -> None:
        self.run_prompt("My text.")
        self.assertEqual(self.run_prompt(Reply(status=500, body={})), 1)

        self.assertEqual(self.undo(), 0)
        self.assertEqual(self.ws.clipboard.text, "my text")

    def test_nothing_to_change_run_keeps_earlier_originals(self) -> None:
        self.run_prompt("My text.")
        self.assertEqual(self.run_prompt("My text."), 0)

        self.assertEqual(self.undo(), 0)
        self.assertEqual(self.ws.clipboard.text, "my text")

    def test_failed_run_write_pushes_no_original(self) -> None:
        self.ws.clipboard.fail_writes = True
        self.run_prompt("My text.")
        self.ws.clipboard.fail_writes = False

        self.assertEqual(self.undo(), REFUSED)

    def test_failed_undo_write_keeps_the_original(self) -> None:
        self.run_prompt("My text.")
        self.ws.clipboard.fail_writes = True

        self.assertEqual(self.undo(), 1)
        self.assertEqual(self.ws.clipboard.text, "My text.")

        self.ws.clipboard.fail_writes = False
        self.assertEqual(self.undo(), 0)
        self.assertEqual(self.ws.clipboard.text, "my text")

    def test_originals_live_in_the_runtime_dir_readable_only_by_the_user(self) -> None:
        self.run_prompt("My text.")

        files = [p for p in self.ws.runtime_dir.iterdir() if p.is_file() and p.name != "lock"]
        self.assertEqual(len(files), 1)
        self.assertEqual(stat.S_IMODE(files[0].stat().st_mode), 0o600)
        self.assertEqual(stat.S_IMODE(self.ws.runtime_dir.stat().st_mode), 0o700)

    def test_undo_never_puts_text_in_stderr_or_notifications(self) -> None:
        self.run_prompt("My text.")
        self.undo()
        self.undo()

        self.assertNotIn("my text", self.ws.stderr.getvalue().lower())
        self.assertNotIn("my text", self.ws.notifier.text.lower())


class OriginalStoreFailureTest(unittest.TestCase):
    def test_run_still_succeeds_when_the_original_cannot_be_kept(self) -> None:
        server = with_server(self, openai_reply("My text."))
        ws = with_workspace(self, "my text")
        ws.write_config(openai_config(server.url))
        ws.runtime_dir.mkdir(mode=0o700)
        (ws.runtime_dir / "originals.json").mkdir()  # makes the store unwritable

        code = app.run("fix", ws.environment())

        self.assertEqual(code, 0)
        self.assertEqual(ws.clipboard.text, "My text.")
        self.assertIn("undo", ws.notifier.text.lower())


if __name__ == "__main__":
    unittest.main()
