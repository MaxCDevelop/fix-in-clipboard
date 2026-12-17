import unittest

from fix_in_clipboard import app, config
from fix_in_clipboard.providers import GROUND_RULES
from tests.support import fake_secret_tool, openai_config, openai_reply, with_server, with_workspace


class RunTest(unittest.TestCase):
    def test_successful_run_replaces_clipboard_text_with_reply(self) -> None:
        server = with_server(self, openai_reply("This is a sentence."))
        ws = with_workspace(self, "this are a sentense.")
        ws.write_config(openai_config(server.url))

        code = app.run("fix", ws.environment())

        self.assertEqual(code, 0)
        self.assertEqual(ws.clipboard.text, "This is a sentence.")

    def test_ground_rules_go_in_system_role_and_text_is_delimited_in_user_message(self) -> None:
        server = with_server(self, openai_reply("Fixed."))
        ws = with_workspace(self, "fixd.")
        ws.write_config(openai_config(server.url))

        app.run("fix", ws.environment())

        request = server.requests[0]
        self.assertEqual(request["path"], "/chat/completions")
        self.assertEqual(request["headers"]["Authorization"], "Bearer sk-secret-test-key")
        body = request["json"]
        self.assertEqual(body["model"], "test-model")
        system, user = body["messages"]
        self.assertEqual(system, {"role": "system", "content": GROUND_RULES})
        self.assertEqual(user["role"], "user")
        self.assertTrue(user["content"].startswith("Fix grammar and spelling."))
        self.assertIn("<text>\nfixd.\n</text>", user["content"])

    def test_non_ascii_text_round_trips_intact(self) -> None:
        text = "Grüße aus Köln: äöüß ÄÖÜ 🙂👍🏽 日本語のテキスト\r\nzweite Zeile\n"
        reply = "Grüße aus Köln! äöüß ÄÖÜ 🙂👍🏽 日本語のテキスト\r\nZweite Zeile\n"
        server = with_server(self, openai_reply(reply))
        ws = with_workspace(self, text)
        ws.write_config(openai_config(server.url))

        code = app.run("fix", ws.environment())

        self.assertEqual(code, 0)
        self.assertEqual(ws.clipboard.text, reply)
        self.assertIn(f"<text>\n{text}\n</text>", server.requests[0]["json"]["messages"][1]["content"])

    def test_problem_before_success_leaves_clipboard_untouched(self) -> None:
        server = with_server(self, openai_reply("ignored"))
        ws = with_workspace(self, "keep me")
        ws.write_config(openai_config(server.url))

        code = app.run("no-such-prompt", ws.environment())

        self.assertEqual(code, 1)
        self.assertEqual(ws.clipboard.text, "keep me")
        self.assertEqual(ws.clipboard.writes, [])
        self.assertEqual(server.requests, [])


class DefaultConfigurationTest(unittest.TestCase):
    def test_first_use_creates_commented_default_with_fix_prompt(self) -> None:
        ws = with_workspace(self, "text")
        fake_secret_tool(self, ws, "sk-from-keyring")

        loaded = config.load(ws.config_dir, ws.env)

        content = (ws.config_dir / "config.toml").read_text()
        self.assertIn("# ", content)
        self.assertEqual(loaded.provider.kind, "openai-compatible")
        self.assertIn("fix", loaded.prompts)
        self.assertEqual(loaded.timeout, 30)
        self.assertEqual(loaded.max_chars, 20000)
        self.assertFalse(loaded.notify_on_success)
        self.assertEqual(loaded.provider.api_key, "sk-from-keyring")
        self.assertEqual(loaded.provider.api_key_from, "command")

    def test_existing_configuration_is_not_overwritten(self) -> None:
        ws = with_workspace(self)
        ws.write_config(openai_config("http://localhost:1"))

        config.load(ws.config_dir, ws.env)

        self.assertEqual((ws.config_dir / "config.toml").read_text(), openai_config("http://localhost:1"))


if __name__ == "__main__":
    unittest.main()
