import unittest

from fix_in_clipboard import app
from fix_in_clipboard.reply_check import NothingToChange, Unusable, Usable, check
from tests.support import openai_config, openai_reply, with_server, with_workspace

USABLE = "usable"
SAME = "nothing to change"
UNUSABLE = "unusable"

CASES: list[tuple[str, str, str, str]] = [
    # (name, clipboard text, reply, expected)
    ("plain fix", "this are wrong", "This is wrong.", USABLE),
    ("identical", "All good.", "All good.", SAME),
    ("identical except outer whitespace", "  All good.\n", "All good.", SAME),
    ("reply adds trailing newline", "All good.", "All good.\n\n", SAME),
    ("inner whitespace differs", "a  b", "a b", USABLE),
    ("empty reply", "text", "", UNUSABLE),
    ("whitespace-only reply", "text", " \n\t ", UNUSABLE),
    # Code fences
    ("whole reply fenced", "fix me", "```\nFix me.\n```", UNUSABLE),
    ("whole reply fenced with language", "fix me", "```text\nFix me.\n```\n", UNUSABLE),
    ("text was fenced already", "```\nprint( 1)\n```", "```\nprint(1)\n```", USABLE),
    ("fence inside the text only", "see:\n```\nx\n```\nend", "See:\n```\nx\n```\nEnd.", USABLE),
    # Quotes
    ("whole reply in double quotes", "fix me", '"Fix me."', UNUSABLE),
    ("whole reply in single quotes", "fix me", "'Fix me.'", UNUSABLE),
    ("whole reply in German quotes", "fix mich", "„Fix mich.“", UNUSABLE),
    ("whole reply in curly quotes", "fix me", "“Fix me.”", UNUSABLE),
    ("whole reply in guillemets", "fix me", "«Fix me.»", UNUSABLE),
    ("text was quoted already", '"fix me"', '"Fix me."', USABLE),
    ("quotes only at one end", 'he said "hi"', 'He said "hi".', USABLE),
    ("two quoted parts", '"a" and "b"', '"A" and "B"', USABLE),
    ("single quotes around text with apostrophe", "its fine", "'It's fine.'", UNUSABLE),
    ("double quotes around quoted word", 'he said hi', '"He said "hi"."', UNUSABLE),
    ("reply wrapped in text tags", "fix me", "<text>\nFix me.\n</text>", UNUSABLE),
    # Preambles
    ("English preamble", "fix me", "Here's the corrected text:\n\nFix me.", UNUSABLE),
    ("English preamble, no blank line", "fix me", "Here is the corrected version:\nFix me.", UNUSABLE),
    ("Sure preamble", "fix me", "Sure! Here is the revised text:\n\nFix me.", UNUSABLE),
    ("bare Sure", "fix me", "Sure!\n\nFix me.", UNUSABLE),
    ("Certainly preamble", "fix me", "Certainly. Here's your text:\nFix me.", UNUSABLE),
    ("translation preamble", "Hallo", "Here's the translation:\nHello", UNUSABLE),
    ("one-line preamble", "fix me", "Here's the corrected text: Fix me.", UNUSABLE),
    ("Sure, here you go", "fix me", "Sure! Here you go.\n\nFix me.", UNUSABLE),
    ("German one-line preamble", "fix mich", "Hier ist der korrigierte Text: Fix mich.", UNUSABLE),
    ("text starts with Here is and a colon on one line", "here is my adress: main st", "Here is my address: Main St", USABLE),
    ("Corrected text label", "fix me", "Corrected text:\nFix me.", UNUSABLE),
    ("German preamble", "fix mich", "Hier ist der korrigierte Text:\n\nFix mich.", UNUSABLE),
    ("German preamble, Gerne", "fix mich", "Gerne! Hier ist die überarbeitete Fassung:\nFix mich.", UNUSABLE),
    ("German bare Natürlich", "fix mich", "Natürlich!\n\nFix mich.", UNUSABLE),
    ("German label", "fix mich", "Korrigierter Text:\nFix mich.", UNUSABLE),
    # Sign-offs
    ("English sign-off", "fix me", "Fix me.\n\nLet me know if you need anything else!", UNUSABLE),
    ("hope sign-off", "fix me", "Fix me.\n\nI hope this helps!", UNUSABLE),
    ("feel free sign-off", "fix me", "Fix me.\n\nFeel free to ask for more changes.", UNUSABLE),
    ("note sign-off", "fix me", "Fix me.\n\nNote: I changed the capitalisation.", UNUSABLE),
    ("German sign-off", "fix mich", "Fix mich.\n\nLass mich wissen, wenn du weitere Änderungen möchtest.", UNUSABLE),
    ("German hope sign-off", "fix mich", "Fix mich.\n\nIch hoffe, das hilft!", UNUSABLE),
    ("German Hinweis", "fix mich", "Fix mich.\n\nHinweis: Ich habe die Groß- und Kleinschreibung korrigiert.", UNUSABLE),
    # Legitimate texts that look a bit like commentary
    ("text starts with Here", "here is my adress", "Here is my address", USABLE),
    ("text starts with Here and a colon", "Here are the steps:\n1. do it", "Here are the steps:\n1. Do it.", USABLE),
    ("text's own colon line, fixed", "Here are teh steps:\n1. do it", "Here are the steps:\n1. Do it.", USABLE),
    ("text ends with a colon", "the options are:", "The options are:", USABLE),
    ("list intro with colon", "I need:\n- milk\n- egs", "I need:\n- milk\n- eggs", USABLE),
    ("text starts with Sure", "sure, see you at 5", "Sure, see you at 5.", USABLE),
    ("text starts with bare Sure", "sure!\nsee you", "Sure!\nSee you.", USABLE),
    ("text ends with let me know", "let me know if it works", "Let me know if it works.", USABLE),
    ("text ends with sign-off line", "Hi,\nthe fix is in.\n\nlet me know if you need anything", "Hi,\nthe fix is in.\n\nLet me know if you need anything.", USABLE),
    ("text has a Note line", "Note: bring the keys\nthx", "Note: bring the keys.\nThanks", USABLE),
    ("German text ends Ich hoffe", "ich hoffe es geht dir gut", "Ich hoffe, es geht dir gut.", USABLE),
    ("German text starts Hier ist", "hier ist mein plan:", "Hier ist mein Plan:", USABLE),
    ("single line ending in colon", "dear team:", "Dear team:", USABLE),
]


class ReplyCheckTest(unittest.TestCase):
    def test_table(self) -> None:
        for name, text, reply, expected in CASES:
            with self.subTest(name):
                outcome = check(text, reply)
                kind = {Usable: USABLE, NothingToChange: SAME, Unusable: UNUSABLE}[type(outcome)]
                self.assertEqual(kind, expected, f"{outcome!r}")

    def test_usable_reply_is_returned_as_is_never_trimmed(self) -> None:
        reply = "\n  Fixed text, with odd spacing.  \n\n"
        self.assertEqual(check("fixd text", reply), Usable(reply))

    def test_unusable_carries_a_reason(self) -> None:
        outcome = check("fix me", "Here's the corrected text:\nFix me.")
        assert isinstance(outcome, Unusable)
        self.assertTrue(outcome.reason)


class RunReplyCheckTest(unittest.TestCase):
    def test_unchanged_reply_leaves_clipboard_and_notifies_nothing_to_change(self) -> None:
        server = with_server(self, openai_reply("All good.\n"))
        ws = with_workspace(self, "All good.")
        ws.write_config(openai_config(server.url))

        code = app.run("fix", ws.environment())

        self.assertEqual(code, 0)
        self.assertEqual(ws.clipboard.writes, [])
        self.assertEqual(ws.clipboard.text, "All good.")
        self.assertIn("nothing to change", ws.notifier.text.lower())

    def test_commentary_wrapped_reply_is_a_failure(self) -> None:
        server = with_server(self, openai_reply("Here's the corrected text:\n\nAll good."))
        ws = with_workspace(self, "all god")
        ws.write_config(openai_config(server.url))

        code = app.run("fix", ws.environment())

        self.assertEqual(code, 1)
        self.assertEqual(ws.clipboard.writes, [])
        self.assertIn("commentary", ws.notifier.text)
        self.assertNotIn("corrected text", ws.notifier.text)

    def test_empty_reply_is_a_failure(self) -> None:
        server = with_server(self, openai_reply(""))
        ws = with_workspace(self, "text")
        ws.write_config(openai_config(server.url))

        self.assertEqual(app.run("fix", ws.environment()), 1)
        self.assertEqual(ws.clipboard.writes, [])


if __name__ == "__main__":
    unittest.main()
