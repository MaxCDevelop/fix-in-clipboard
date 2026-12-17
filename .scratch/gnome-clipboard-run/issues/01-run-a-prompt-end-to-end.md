# 01: Run a Prompt end to end (happy path)

**What to build:** Pressing a GNOME **Shortcut** bound to `run fix` replaces the clipboard text with the **Model**'s rewrite. This is the tracer bullet: the thinnest complete path through every part. It covers the installable Python package with the `run <prompt-name>` subcommand, and a commented default configuration created on first use with one OpenAI-compatible **Provider** and a ready-made "fix" **Prompt**. It also covers the fixed **Ground rules**, the GNOME clipboard adapter (read text; write and keep serving until fetched, per ADR 0002), and the OpenAI-compatible **Provider** client. Failures, refusals and notifications come in later tickets; here a problem may simply exit non-zero with a message on stderr, as long as the clipboard is never changed on any path other than success.

See spec: `.scratch/gnome-clipboard-run/spec.md` (Implementation Decisions: Shape, Clipboard port, Provider client, Configuration, Ground rules). Reference behaviour for the GTK adapter: branch `prototype/gnome-clipboard`.

**Blocked by:** None (can start immediately)

**Status:** resolved

- [x] Package is pip/pipx-installable and exposes the `run <prompt-name>` subcommand
- [x] On first use, a commented default configuration is created with one OpenAI-compatible `[provider]` and a "fix" **Prompt**
- [x] **Ground rules** are fixed in code and sent in the system role; the **Instruction** plus the delimited clipboard text go in the user message
- [x] The **Run** entry point takes the Clipboard port and other dependencies by injection; tests drive it with an in-memory fake clipboard
- [x] The OpenAI-compatible client is tested against a local fake HTTP server (real request and response code, `localhost` base URL)
- [x] Test: a successful **Run** replaces the fake clipboard text with the reply
- [x] Test: non-ASCII text (umlauts, emoji, CJK) round-trips intact
- [x] GNOME adapter follows ADR 0002: `GDK_BACKEND=x11` before GTK loads; read targets, then image check, then `wait_for_text()`; after `set_text`, run a main loop until the `UTF8_STRING` request is answered, capped at about 1 s; no `store()`, no fixed sleep
- [x] Manual check on GNOME 46 Wayland: copy text, press a real **Shortcut**, paste immediately into a native Wayland app and into an Xwayland app; both get the rewrite

## Comments

- 2026-12-17: Implemented in commit 803ffd6; acceptance tests pass. Marked resolved.
