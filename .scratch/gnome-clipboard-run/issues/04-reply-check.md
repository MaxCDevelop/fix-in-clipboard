# 04: Reply check

**What to build:** Before the reply is written, plain code decides whether it is **Usable**, **Nothing to change**, or **Unusable**. An unchanged reply leaves the clipboard alone and tells the user "nothing to change". An empty reply or one wrapped in commentary is a **Failure**. The check never makes another request to the **Provider**.

See spec: user stories 2, 5, 21; Implementation Decisions: Reply check, Run sequence; Testing Decisions: reply check table.

**Blocked by:** 02

**Status:** resolved

- [x] Reply check is a pure function `(text, reply) -> Usable | NothingToChange | Unusable(reason)` with no I/O and no LLM call
- [x] Equal after trimming leading/trailing whitespace on both → "nothing to change" notification, exit 0, clipboard untouched
- [x] Empty or whitespace-only reply → **Failure**
- [x] Commentary → **Failure**: a whole-reply code fence or quotes the clipboard text didn't have; a preamble first line ("Here's the corrected text:", "Hier ist der korrigierte Text:"); a sign-off last line ("Let me know if…")
- [x] A **Usable** reply is written as-is, never trimmed or edited
- [x] Table test covers German and English preambles and sign-offs, fences, quotes, and legitimate texts that start with "Here" or end with a colon (must stay **Usable**)
- [x] Entry-point tests via the fake HTTP server: unchanged reply and commentary-wrapped reply

## Comments

- 2026-12-17: Implemented in commit ac462d3; acceptance tests pass. Marked resolved.
