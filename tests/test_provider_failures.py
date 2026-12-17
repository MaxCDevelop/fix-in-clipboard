import socket
import time
import unittest

from fix_in_clipboard import app
from tests.support import Reply, openai_config, openai_reply, with_server, with_workspace

SECRET = "sk-secret-test-key"


class ProviderFailureTest(unittest.TestCase):
    def run_against(self, base_url: str, **config: str):  # type: ignore[no-untyped-def]
        ws = with_workspace(self, "original text")
        ws.write_config(openai_config(base_url, **config))
        code = app.run("fix", ws.environment())
        self.assertEqual(code, 1)
        self.assertEqual(ws.clipboard.writes, [])
        self.assertEqual(ws.clipboard.text, "original text")
        self.assertNotIn(SECRET, ws.stderr.getvalue())
        self.assertNotIn(SECRET, ws.notifier.text)
        return ws

    def test_http_errors_name_the_cause(self) -> None:
        for status, cause in [(401, "authentication"), (403, "authentication"),
                              (429, "rate limit"), (500, "server error"), (503, "server error")]:
            with self.subTest(status=status):
                server = with_server(self, Reply(status=status, body={"error": {"message": SECRET}}))
                ws = self.run_against(server.url)
                self.assertIn(cause, ws.notifier.text.lower())
                self.assertIn(str(status), ws.notifier.text)

    def test_slow_provider_times_out_instead_of_hanging(self) -> None:
        server = with_server(self, Reply(body={"choices": []}, delay=2))
        started = time.monotonic()

        ws = self.run_against(server.url, timeout="0.3")

        self.assertLess(time.monotonic() - started, 1.5)
        self.assertIn("did not answer", ws.notifier.text)

    def test_trickling_provider_times_out_on_the_total_time(self) -> None:
        server = with_server(self, Reply(body={"choices": [], "padding": "x" * 40}, trickle=0.1))
        started = time.monotonic()

        ws = self.run_against(server.url, timeout="0.5")

        self.assertLess(time.monotonic() - started, 1.5)
        self.assertIn("did not answer", ws.notifier.text)

    def test_base_url_query_string_is_kept_after_the_path(self) -> None:
        server = with_server(self, openai_reply("Original text."))
        ws = with_workspace(self, "original text")
        ws.write_config(openai_config(server.url + "/openai/deployments/d?api-version=2024-10-21"))

        self.assertEqual(app.run("fix", ws.environment()), 0)
        self.assertEqual(
            server.requests[0]["path"],
            "/openai/deployments/d/chat/completions?api-version=2024-10-21",
        )

    def test_timeout_defaults_to_30_seconds(self) -> None:
        server = with_server(self, openai_reply("ok"))
        ws = with_workspace(self, "x")
        ws.write_config(openai_config(server.url))
        from fix_in_clipboard import config
        self.assertEqual(config.load(ws.config_dir, ws.env).timeout, 30)

    def test_malformed_json_is_a_failure(self) -> None:
        server = with_server(self, Reply(body="this is not json {"))
        ws = self.run_against(server.url)
        self.assertIn("not valid JSON", ws.notifier.text)

    def test_json_without_a_reply_is_a_failure(self) -> None:
        server = with_server(self, Reply(body={"unexpected": True}))
        ws = self.run_against(server.url)
        self.assertIn("without text", ws.notifier.text)

    def test_unreachable_endpoint_is_a_failure(self) -> None:
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        ws = self.run_against(f"http://127.0.0.1:{port}")
        self.assertIn("cannot reach", ws.notifier.text)

    def test_reply_cut_off_at_length_limit_is_a_failure(self) -> None:
        server = with_server(self, openai_reply("half a sent", finish_reason="length"))
        ws = self.run_against(server.url)
        self.assertIn("cut off", ws.notifier.text)


if __name__ == "__main__":
    unittest.main()
