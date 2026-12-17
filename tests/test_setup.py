import io
import unittest

from fix_in_clipboard import app
from tests.support import fake_secret_tool, openai_config, openai_reply, with_server, with_workspace

VALID_PROVIDER = '[provider]\nkind = "openai-compatible"\nbase_url = "http://127.0.0.1:9"\nmodel = "m"\napi_key = "sk-secret"\n'


class ListTest(unittest.TestCase):
    def test_list_shows_prompts_provider_and_model_but_never_the_key(self) -> None:
        ws = with_workspace(self)
        ws.write_config(openai_config("http://127.0.0.1:9"))
        out = io.StringIO()

        code = app.list_config(ws.environment(), out)

        self.assertEqual(code, 0)
        text = out.getvalue()
        for expected in ("fix", "translate", "Fix grammar and spelling.", "openai-compatible", "test-model"):
            self.assertIn(expected, text)
        self.assertNotIn("sk-secret-test-key", text)
        self.assertNotIn("sk-secret-test-key", ws.stderr.getvalue())

    def test_list_never_shows_a_key_from_the_environment(self) -> None:
        ws = with_workspace(self)
        ws.write_config(VALID_PROVIDER.replace('api_key = "sk-secret"', 'api_key_env = "MY_KEY"'))
        ws.env["MY_KEY"] = "sk-env-secret"
        out = io.StringIO()

        app.list_config(ws.environment(), out)

        self.assertNotIn("sk-env-secret", out.getvalue())
        self.assertIn("MY_KEY", out.getvalue())

    def test_list_reports_configuration_errors(self) -> None:
        ws = with_workspace(self)
        ws.write_config("[prompts.fix]\ninstruction = 'x'\n")

        code = app.list_config(ws.environment(), io.StringIO())

        self.assertEqual(code, 1)
        self.assertIn("provider", ws.stderr.getvalue())


class ShortcutsTest(unittest.TestCase):
    def test_shortcuts_prints_one_command_per_prompt_plus_undo(self) -> None:
        ws = with_workspace(self)
        ws.write_config(openai_config("http://127.0.0.1:9"))
        out = io.StringIO()

        code = app.shortcuts(ws.environment(), out, "/home/u/.local/bin/fix-in-clipboard")

        self.assertEqual(code, 0)
        text = out.getvalue()
        self.assertIn("/home/u/.local/bin/fix-in-clipboard run fix", text)
        self.assertIn("/home/u/.local/bin/fix-in-clipboard run translate", text)
        self.assertIn("/home/u/.local/bin/fix-in-clipboard undo", text)
        self.assertIn("Settings", text)

    def test_prompt_names_are_quoted_for_the_command_line(self) -> None:
        ws = with_workspace(self)
        ws.write_config(VALID_PROVIDER + '[prompts."make formal"]\ninstruction = "x"\n')
        out = io.StringIO()

        app.shortcuts(ws.environment(), out, "/bin/fix-in-clipboard")

        self.assertIn("/bin/fix-in-clipboard run 'make formal'", out.getvalue())


class ConfigurationErrorTest(unittest.TestCase):
    def run_with_config(self, content: str, env: dict[str, str] | None = None):  # type: ignore[no-untyped-def]
        ws = with_workspace(self, "text")
        ws.write_config(content)
        ws.env.update(env or {})
        code = app.run("fix", ws.environment())
        return code, ws

    def assert_error_names(self, key: str, content: str, env: dict[str, str] | None = None) -> None:
        code, ws = self.run_with_config(content, env)
        self.assertEqual(code, 1)
        self.assertIn(key, ws.stderr.getvalue())
        self.assertIn(key, ws.notifier.text)
        self.assertEqual(ws.clipboard.writes, [])

    def test_errors_name_the_offending_key(self) -> None:
        prompt = '[prompts.fix]\ninstruction = "x"\n'
        cases = {
            "missing provider": ("provider", prompt),
            "missing kind": ("provider.kind", '[provider]\nmodel = "m"\napi_key = "k"\n' + prompt),
            "unknown kind": ("provider.kind", VALID_PROVIDER.replace("openai-compatible", "gemini") + prompt),
            "missing model": ("provider.model", VALID_PROVIDER.replace('model = "m"\n', "") + prompt),
            "missing base_url": ("provider.base_url", VALID_PROVIDER.replace('base_url = "http://127.0.0.1:9"\n', "") + prompt),
            "two key sources": ("provider.api_key", VALID_PROVIDER + 'api_key_env = "X"\n' + prompt),
            "key command not a list": ("provider.api_key_command", VALID_PROVIDER.replace('api_key = "sk-secret"', 'api_key_command = "secret-tool lookup x y"') + prompt),
            "key command empty list": ("provider.api_key_command", VALID_PROVIDER.replace('api_key = "sk-secret"', "api_key_command = []") + prompt),
            "missing key": ("provider.api_key", VALID_PROVIDER.replace('api_key = "sk-secret"\n', "") + prompt),
            "model not a string": ("provider.model", VALID_PROVIDER.replace('model = "m"', "model = 5") + prompt),
            "timeout not a number": ("timeout", 'timeout = "long"\n' + VALID_PROVIDER + prompt),
            "timeout negative": ("timeout", "timeout = -1\n" + VALID_PROVIDER + prompt),
            "max_chars not whole": ("max_chars", "max_chars = 1.5\n" + VALID_PROVIDER + prompt),
            "notify not bool": ("notify_on_success", 'notify_on_success = "yes"\n' + VALID_PROVIDER + prompt),
            "instruction missing": ("prompts.fix.instruction", VALID_PROVIDER + "[prompts.fix]\n"),
            "unknown prompt": ("prompts.fix", VALID_PROVIDER + '[prompts.other]\ninstruction = "x"\n'),
            "per-prompt provider": ("prompts.fix.provider", VALID_PROVIDER + prompt + 'provider = "x"\n'),
            "per-prompt model": ("prompts.fix.model", VALID_PROVIDER + prompt + 'model = "x"\n'),
            "unknown top-level key": ("modle", 'modle = "x"\n' + VALID_PROVIDER + prompt),
            "unknown provider key": ("provider.api_kye", VALID_PROVIDER + 'api_kye = "x"\n' + prompt),
            "not TOML": ("config.toml", "this is = = not toml"),
        }
        for name, (key, content) in cases.items():
            with self.subTest(name):
                self.assert_error_names(key, content)

    def test_api_key_env_reads_the_key_from_the_environment(self) -> None:
        server = with_server(self, openai_reply("Text."))
        content = openai_config(server.url).replace('api_key = "sk-secret-test-key"', 'api_key_env = "MY_KEY"')

        code, _ = self.run_with_config(content, {"MY_KEY": "sk-from-env"})

        self.assertEqual(code, 0)
        self.assertEqual(server.requests[0]["headers"]["Authorization"], "Bearer sk-from-env")

    def test_missing_environment_variable_is_a_configuration_error(self) -> None:
        content = VALID_PROVIDER.replace('api_key = "sk-secret"', 'api_key_env = "MY_KEY"') + '[prompts.fix]\ninstruction = "x"\n'
        self.assert_error_names("provider.api_key_env", content)
        code, ws = self.run_with_config(content)
        self.assertIn("MY_KEY", ws.notifier.text)


KEY_COMMAND = '["secret-tool", "lookup", "service", "x"]'


class ApiKeyCommandTest(unittest.TestCase):
    def config_with_command(self, url: str = "http://127.0.0.1:9") -> str:
        return openai_config(url).replace('api_key = "sk-secret-test-key"', f"api_key_command = {KEY_COMMAND}")

    def test_the_key_comes_from_the_command_output(self) -> None:
        server = with_server(self, openai_reply("Text."))
        ws = with_workspace(self, "text")
        ws.write_config(self.config_with_command(server.url))
        fake_secret_tool(self, ws, "sk-from-keyring\n")

        code = app.run("fix", ws.environment())

        self.assertEqual(code, 0)
        self.assertEqual(server.requests[0]["headers"]["Authorization"], "Bearer sk-from-keyring")

    def test_list_names_the_command_but_never_shows_the_key(self) -> None:
        ws = with_workspace(self)
        ws.write_config(self.config_with_command())
        fake_secret_tool(self, ws, "sk-from-keyring")
        out = io.StringIO()

        self.assertEqual(app.list_config(ws.environment(), out), 0)

        self.assertIn("command secret-tool", out.getvalue())
        self.assertNotIn("sk-from-keyring", out.getvalue() + ws.stderr.getvalue())

    def test_command_failures_are_configuration_errors_without_its_output(self) -> None:
        cases = {
            "exit status": ("leaked-output", 1, "exited with status 1"),
            "no output": (None, 0, "printed no key"),
            "two lines": ("sk-a\nleaked-output", 0, "more than one line"),
        }
        for name, (printed, status, message) in cases.items():
            with self.subTest(name):
                ws = with_workspace(self, "text")
                ws.write_config(self.config_with_command())
                fake_secret_tool(self, ws, printed, status)

                code = app.run("fix", ws.environment())

                self.assertEqual(code, 1)
                self.assertIn("provider.api_key_command", ws.stderr.getvalue())
                self.assertIn(message, ws.stderr.getvalue())
                self.assertNotIn("leaked-output", ws.stderr.getvalue() + ws.notifier.text)
                self.assertEqual(ws.clipboard.writes, [])

    def test_a_missing_command_is_a_configuration_error(self) -> None:
        ws = with_workspace(self, "text")
        ws.write_config(self.config_with_command().replace("secret-tool", "no-such-command-here"))
        ws.env["PATH"] = "/nonexistent"

        self.assertEqual(app.run("fix", ws.environment()), 1)

        self.assertIn("no-such-command-here: command not found", ws.stderr.getvalue())


class SetupHintsTest(unittest.TestCase):
    def test_shortcuts_warn_when_the_key_comes_from_the_environment(self) -> None:
        ws = with_workspace(self)
        ws.write_config(openai_config("http://127.0.0.1:9").replace('api_key = "sk-secret-test-key"', 'api_key_env = "MY_KEY"'))
        ws.env["MY_KEY"] = "sk-env"
        out = io.StringIO()

        app.shortcuts(ws.environment(), out, "/bin/fix-in-clipboard")

        self.assertIn("api_key_command", out.getvalue())

    def test_shortcuts_dont_warn_for_a_key_command(self) -> None:
        ws = with_workspace(self)
        ws.write_config(openai_config("http://127.0.0.1:9").replace('api_key = "sk-secret-test-key"', f"api_key_command = {KEY_COMMAND}"))
        fake_secret_tool(self, ws, "sk-x")
        out = io.StringIO()

        app.shortcuts(ws.environment(), out, "/bin/fix-in-clipboard")

        self.assertNotIn("Warning", out.getvalue())

    def test_list_fails_and_says_how_to_fix_a_missing_gtk(self) -> None:
        ws = with_workspace(self)
        ws.write_config(openai_config("http://127.0.0.1:9"))
        out = io.StringIO()

        code = app.list_config(ws.environment(), out, "GTK 3 is missing. Reinstall with /usr/bin/python3.")

        self.assertEqual(code, 1)
        self.assertIn("/usr/bin/python3", ws.stderr.getvalue())
        self.assertIn("fix", out.getvalue())

    def test_the_gtk_fix_names_the_system_python(self) -> None:
        from fix_in_clipboard.gnome_clipboard import gtk_fix

        self.assertIn("--python /usr/bin/python3", gtk_fix())
        self.assertIn("--system-site-packages", gtk_fix())


if __name__ == "__main__":
    unittest.main()
