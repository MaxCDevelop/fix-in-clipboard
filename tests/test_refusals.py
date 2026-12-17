import unittest

from fix_in_clipboard import app
from fix_in_clipboard.clipboard import Image, Unavailable
from tests.support import (
    RecordingNotifier,
    openai_config,
    openai_reply,
    with_server,
    with_workspace,
)

REFUSED = 2


class RefusalTest(unittest.TestCase):
    def setUp(self) -> None:
        self.server = with_server(self, openai_reply("rewritten"))

    def workspace(self, text: str | None = "some text", **config: str):  # type: ignore[no-untyped-def]
        ws = with_workspace(self, text)
        ws.write_config(openai_config(self.server.url, **config))
        return ws

    def assert_untouched(self, ws, text: str | None) -> None:  # type: ignore[no-untyped-def]
        self.assertEqual(ws.clipboard.writes, [])
        self.assertEqual(ws.clipboard.text, text)
        self.assertEqual(self.server.requests, [])

    def test_empty_clipboard_is_refused(self) -> None:
        ws = self.workspace(None)

        code = app.run("fix", ws.environment())

        self.assertEqual(code, REFUSED)
        self.assert_untouched(ws, None)
        self.assertIn("empty", ws.notifier.text.lower())

    def test_image_in_clipboard_is_refused(self) -> None:
        ws = self.workspace()
        ws.clipboard.state = Image()

        code = app.run("fix", ws.environment())

        self.assertEqual(code, REFUSED)
        self.assertEqual(ws.clipboard.writes, [])
        self.assertEqual(ws.clipboard.state, Image())
        self.assertEqual(self.server.requests, [])
        self.assertIn("image", ws.notifier.text.lower())

    def test_text_over_default_size_limit_is_refused(self) -> None:
        ws = self.workspace("x" * 20001)

        code = app.run("fix", ws.environment())

        self.assertEqual(code, REFUSED)
        self.assert_untouched(ws, "x" * 20001)
        self.assertIn("20000", ws.notifier.text)

    def test_text_at_the_size_limit_is_sent(self) -> None:
        ws = self.workspace("x" * 20000)

        self.assertEqual(app.run("fix", ws.environment()), 0)

    def test_size_limit_is_configurable(self) -> None:
        ws = self.workspace("twelve chars", max_chars="5")

        code = app.run("fix", ws.environment())

        self.assertEqual(code, REFUSED)
        self.assert_untouched(ws, "twelve chars")

    def test_unavailable_clipboard_fails_with_the_reason(self) -> None:
        ws = self.workspace()
        ws.clipboard.state = Unavailable("Xwayland is not available")

        code = app.run("fix", ws.environment())

        self.assertEqual(code, 1)
        self.assertEqual(ws.clipboard.writes, [])
        self.assertEqual(self.server.requests, [])
        self.assertIn("Xwayland", ws.notifier.text)

    def test_failed_clipboard_write_is_a_failure_with_notification(self) -> None:
        ws = self.workspace("some text")
        ws.clipboard.fail_writes = True

        code = app.run("fix", ws.environment())

        self.assertEqual(code, 1)
        self.assertEqual(ws.clipboard.text, "some text")
        self.assertIn("clipboard", ws.notifier.text.lower())


class NotificationTest(unittest.TestCase):
    def test_success_does_not_notify_by_default(self) -> None:
        server = with_server(self, openai_reply("rewritten"))
        ws = with_workspace(self, "text")
        ws.write_config(openai_config(server.url))

        code = app.run("fix", ws.environment())

        self.assertEqual(code, 0)
        self.assertEqual(ws.notifier.messages, [])

    def test_success_notifies_when_turned_on(self) -> None:
        server = with_server(self, openai_reply("rewritten"))
        ws = with_workspace(self, "text")
        ws.write_config(openai_config(server.url, notify_on_success="true"))

        app.run("fix", ws.environment())

        self.assertEqual(len(ws.notifier.messages), 1)

    def test_notification_failure_never_fails_a_run(self) -> None:
        server = with_server(self, openai_reply("rewritten"))
        ws = with_workspace(self, "text")
        ws.write_config(openai_config(server.url, notify_on_success="true"))
        ws.notifier = RecordingNotifier(fail=True)

        self.assertEqual(app.run("fix", ws.environment()), 0)
        self.assertEqual(ws.clipboard.text, "rewritten")

    def test_notification_failure_keeps_the_refusal_exit_code(self) -> None:
        ws = with_workspace(self, None)
        ws.write_config(openai_config("http://127.0.0.1:9"))
        ws.notifier = RecordingNotifier(fail=True)

        self.assertEqual(app.run("fix", ws.environment()), REFUSED)

    def test_clipboard_text_and_reply_are_never_logged_or_notified(self) -> None:
        server = with_server(self, openai_reply("REPLY-SECRET"))
        ws = with_workspace(self, "CLIP-SECRET")
        ws.write_config(openai_config(server.url, notify_on_success="true"))
        ws.clipboard.fail_writes = True

        app.run("fix", ws.environment())

        for leaked in ("CLIP-SECRET", "REPLY-SECRET"):
            self.assertNotIn(leaked, ws.stderr.getvalue())
            self.assertNotIn(leaked, ws.notifier.text)


if __name__ == "__main__":
    unittest.main()
