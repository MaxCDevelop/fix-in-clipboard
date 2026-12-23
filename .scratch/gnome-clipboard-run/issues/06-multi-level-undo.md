# 06: Multi-level Undo

**What to build:** An `undo` subcommand bound to its own **Shortcut**. Every successful **Run** keeps its **Original**; each **Undo** puts the newest one back, stepping back one **Run** at a time. If the user copied something else since the newest successful **Run**, all **Originals** are discarded and **Undo** is a **Refusal** ("nothing to undo"). **Originals** last only for the login session. There is no redo.

See spec: user stories 26–32; Implementation Decisions: Original store, Run sequence, Exit codes.

**Blocked by:** 02

**Status:** resolved

- [x] `undo` subcommand exists and is wired to the same entry point style as `run`
- [x] **Originals** are a stack of (original, reply) entries in a per-user, session-only location (emptied at logout), file mode 0600
- [x] A successful **Run** pushes an entry only after the clipboard write succeeds; if the clipboard text it read is not the newest entry's reply, the stack is cleared first
- [x] Test: "fix" then "translate", then **Undo** twice → fixed text, then the text from before "fix"; a third **Undo** is a **Refusal**
- [x] Test: **Undo** after the user copied something else → **Refusal**, clipboard untouched, stack cleared
- [x] Test: a **Run** on newly copied text clears the old stack before pushing
- [x] Test: a failed **Run** after a successful one keeps the earlier **Originals** (and, once 04 is done, so does a "nothing to change" **Run**)
- [x] **Undo** pops only after its clipboard write succeeds
- [x] **Undo** with nothing to restore → notification, exit 2
- [x] Manual check on GNOME 46: two **Runs** then two **Undos** from real **Shortcuts**

## Comments

- 2026-12-17: Implemented in commit 999d510; acceptance tests pass. Marked resolved.
