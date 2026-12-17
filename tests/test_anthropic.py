import unittest

from fix_in_clipboard import app
from fix_in_clipboard.providers import GROUND_RULES
from tests.support import Reply, anthropic_reply, with_server, with_workspace


def anthropic_config(base_url: str) -> str:
    return f'''
[provider]
kind = "anthropic"
base_url = "{base_url}"
model = "claude-test"
api_key = "sk-ant-secret"

[prompts.fix]
instruction = "Fix grammar and spelling."
'''


class AnthropicProviderTest(unittest.TestCase):
    def run_with(self, *replies: Reply, text: str = "this are wrong"):  # type: ignore[no-untyped-def]
        server = with_server(self, *replies)
        ws = with_workspace(self, text)
        ws.write_config(anthropic_config(server.url))
        code = app.run("fix", ws.environment())
        return server, ws, code

    def test_successful_run_replaces_clipboard_text(self) -> None:
        _, ws, code = self.run_with(anthropic_reply("This is right."))

        self.assertEqual(code, 0)
        self.assertEqual(ws.clipboard.text, "This is right.")

    def test_wire_format_uses_messages_api_with_ground_rules_in_system(self) -> None:
        server, _, _ = self.run_with(anthropic_reply("This is right."))

        request = server.requests[0]
        self.assertEqual(request["path"], "/v1/messages")
        self.assertEqual(request["headers"]["x-api-key"], "sk-ant-secret")
        self.assertEqual(request["headers"]["anthropic-version"], "2026-10-21")
        body = request["json"]
        self.assertEqual(body["model"], "claude-test")
        self.assertEqual(body["system"], GROUND_RULES)
        self.assertGreater(body["max_tokens"], 0)
        [message] = body["messages"]
        self.assertEqual(message["role"], "user")
        self.assertTrue(message["content"].startswith("Fix grammar and spelling."))
        self.assertIn("<text>\nthis are wrong\n</text>", message["content"])

    def test_cut_off_reply_is_a_failure(self) -> None:
        _, ws, code = self.run_with(anthropic_reply("This is", stop_reason="max_tokens"))

        self.assertEqual(code, 1)
        self.assertEqual(ws.clipboard.writes, [])

    def test_refusal_is_a_failure(self) -> None:
        _, ws, code = self.run_with(anthropic_reply("", stop_reason="refusal"))

        self.assertEqual(code, 1)
        self.assertEqual(ws.clipboard.writes, [])
        self.assertIn("declined", ws.notifier.text)

    def test_http_error_names_the_cause(self) -> None:
        _, ws, code = self.run_with(Reply(status=401, body={"type": "error"}))

        self.assertEqual(code, 1)
        self.assertIn("authentication", ws.notifier.text.lower())

    def test_base_url_defaults_to_anthropic(self) -> None:
        from fix_in_clipboard import config

        ws = with_workspace(self)
        ws.write_config('[provider]\nkind = "anthropic"\nmodel = "m"\napi_key = "k"\n')

        self.assertEqual(config.load(ws.config_dir, ws.env).provider.base_url, "https://api.anthropic.com")


if __name__ == "__main__":
    unittest.main()
