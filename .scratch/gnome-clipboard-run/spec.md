# Spec: Run and Undo on GNOME

Status: ready-for-agent

## Problem Statement

When I write text anywhere on my GNOME desktop (a chat window, a browser form, a terminal, an email), I want to fix its grammar or rewrite it with an LLM without leaving that app. Today I have to copy the text, switch to a chat UI, paste it with an explanation of what I want, wait, copy the answer, switch back and paste. That costs time and focus. Also, I can't easily reuse my own wordings of what I want ("fix grammar", "make it more formal", "translate to English") across apps.

Wayland makes the obvious tricks unreliable. Simulating Ctrl+C/Ctrl+V needs root or extra setup and can paste into the wrong window. Background programs can't grab global keys. On GNOME, a process without a focused window can't even reach the Wayland clipboard (ADR 0001, ADR 0002).

## Solution

`fix-in-clipboard` is a command that runs once and exits. I bind it to a GNOME custom **Shortcut**, one per **Prompt**. I copy text myself and press the **Shortcut**. The command reads the clipboard and sends the text to my configured **Provider** with the **Prompt**'s **Instruction** and the fixed **Ground rules**. It then replaces the clipboard text with the reply, and I paste it myself. If anything goes wrong, the clipboard is left exactly as it was and I get a desktop notification saying why. After a successful **Run**, a separate **Undo** **Shortcut** puts the **Original** back.

On GNOME the clipboard is accessed through GTK 3 forced onto Xwayland, as decided in ADR 0002. The tool never selects, copies or pastes for me (ADR 0001).

## User Stories

1. As a desktop user, I want to press a **Shortcut** after copying text, so that the clipboard holds an LLM rewrite of that text without me opening another app.
2. As a desktop user, I want the clipboard to hold only the rewritten text after a **Run**, so that a normal paste inserts it with no extra commentary.
3. As a desktop user, I want the rewrite to keep the language of my text unless the **Instruction** says otherwise, so that a German message stays German when I only ask for a grammar fix.
4. As a desktop user, I want the rewrite to keep my formatting (line breaks, lists, indentation, Markdown), so that pasted text looks like what I copied.
5. As a desktop user, I want to define several named **Prompts** (such as "fix", "formal", "translate-en"), so that I can apply different rewrites with different **Shortcuts**.
6. As a desktop user, I want to edit the **Instruction** of a **Prompt** in a plain-text configuration file, so that I can tune how the LLM rewrites my text.
7. As a desktop user, I want a ready-made "fix" **Prompt** out of the box, so that grammar and spelling fixes work before I customise anything.
8. As a desktop user, I want the **Ground rules** applied to every **Prompt** automatically, so that I don't have to repeat "reply with only the text" in each **Instruction**.
9. As a desktop user, I want to configure an OpenAI-compatible **Provider** (OpenAI, Azure OpenAI, Open WebUI, LiteLLM) by base URL, model and API key, so that I can use the endpoint my company or I already have.
10. As a desktop user, I want to configure an Anthropic **Provider** by model and API key, so that I can use Claude directly.
11. As a desktop user, I want to keep API keys out of the configuration file by naming an environment variable instead, so that I don't store secrets in plain text that I might share.
12. As a desktop user, I want to configure more than one **Provider** and choose a default, so that I can switch endpoints without rewriting my configuration.
13. As a desktop user, I want a **Prompt** to name a specific **Provider** (and optionally a model), so that cheap rewrites use a small model and harder ones use a stronger one.
14. As a desktop user, I want the command to fail with a notification when the clipboard is empty, so that I know nothing was sent and nothing changed.
15. As a desktop user, I want the command to refuse a **Run** when the clipboard holds an image, so that an image is never lost or replaced by unrelated text.
16. As a desktop user, I want the clipboard untouched whenever a **Run** fails (network error, timeout, authentication error, rate limit, empty reply, bad configuration), so that I never lose what I copied.
17. As a desktop user, I want a desktop notification that names the cause when a **Run** fails, so that I can fix my configuration or try again.
18. As a desktop user, I want an optional notification when a **Run** succeeds, so that I know the clipboard is ready to paste. It should be off by default to avoid noise.
19. As a desktop user, I want a **Run** to give up after a configurable timeout, so that a hanging **Provider** doesn't leave a stray process behind.
20. As a desktop user, I want a second **Shortcut** press during a **Run** to be refused with a notification, so that two **Runs** can't race and overwrite each other's results.
21. As a desktop user, I want to press an **Undo** **Shortcut** after a **Run**, so that I get my **Original** text back if I don't like the rewrite.
22. As a desktop user, I want **Undo** to keep working until the next successful **Run**, so that pressing it twice (or after copying something else) still gives me the **Original**.
23. As a desktop user, I want **Undo** to tell me when there is no **Original** to restore, so that I know nothing happened.
24. As a desktop user, I want a failed **Run** not to replace the stored **Original**, so that **Undo** still restores the text from before my last successful **Run**.
25. As a privacy-conscious user, I want the **Original** stored only in my user state directory, readable only by me, so that other users on the machine can't read what I copied.
26. As a privacy-conscious user, I want clipboard text never written to logs by default, so that sensitive text doesn't end up in journal files.
27. As a desktop user, I want the clipboard write to be complete before the command exits, so that my paste works reliably right after the **Run** (ADR 0002: wait for mutter's selection request, capped at about 1 s).
28. As a desktop user, I want the command to fail cleanly with a notification when Xwayland is not available, so that I understand why it doesn't work and my clipboard is untouched.
29. As a desktop user, I want to see how to bind each **Prompt** and **Undo** to a GNOME custom **Shortcut** (the exact command line to paste into Settings), so that setup takes a minute.
30. As a desktop user, I want to list my configured **Prompts** and **Providers** from the terminal, so that I can check my configuration before binding **Shortcuts**.
31. As a desktop user, I want clear errors on the terminal and in the notification for a malformed configuration (unknown **Provider**, missing API key, unknown **Prompt** name), so that I can fix it without guessing.
32. As a desktop user, I want to run a **Prompt** from the terminal with the same command the **Shortcut** uses, so that I can debug a **Shortcut** that seems to do nothing.
33. As a desktop user, I want meaningful exit codes, so that I or a script can tell success, refusal (empty or image clipboard) and failure apart.
34. As a desktop user, I want non-ASCII text (umlauts, emoji, CJK) to round-trip without corruption, so that rewrites work in any language.
35. As a desktop user, I want long clipboard texts handled up to a configurable size limit and refused with a notification beyond it, so that I don't accidentally send a huge paste and pay for it.
36. As a desktop user, I want the reply to replace the clipboard as-is, with no added quotes or code fences beyond what the LLM was told not to add, so that the result is predictable.
37. As a desktop user, I want a sensible default configuration created on first use, with comments, so that I can see every option in one place.
38. As a maintainer, I want the clipboard access behind one small interface, so that a KDE clipboard path (still open per ADR 0002) can be added without touching **Run** logic.
39. As a maintainer, I want the **Provider** wire formats isolated per kind (OpenAI-compatible, Anthropic), so that adding a kind doesn't touch clipboard or **Undo** logic.

## Implementation Decisions

- **Language and runtime:** Python 3 with PyGObject (GTK 3), matching the `Gtk.Clipboard` approach in ADR 0002. GTK 3 PyGObject is available on stock Ubuntu 24.04 / GNOME 46. Prefer the standard library for HTTP so there are no extra dependencies.
- **Shape (ADR 0001):** one executable with subcommands, started by a GNOME custom **Shortcut** and exiting after one **Run** or **Undo**:
  - `run <prompt-name>`: one **Run** with the named **Prompt**.
  - `undo`: **Undo**.
  - `list`: show **Prompts**, **Providers** and the default, without secrets.
  - `shortcuts`: print the command line to bind for each **Prompt** and for **Undo**, with brief GNOME Settings instructions. Writing GNOME keybindings automatically is out of scope.
- **Modules** (deep modules with small interfaces):
  - **Clipboard** port: `read() -> Text(str) | Empty | Image | Unavailable` and `write(text) -> ok | failed`. The GNOME adapter implements ADR 0002 exactly:
    - Set `GDK_BACKEND=x11` before GTK loads, and fail with `Unavailable` if `Gtk.init_check()` fails.
    - Read in this order: targets, then the image check, then `wait_for_text()`. Never ask for a specific MIME target.
    - After `set_text`, run a main loop until the `UTF8_STRING` selection request has been answered, capped at about 1 s. No `store()` and no fixed sleep.
  - **Provider** client: `rewrite(instruction, ground_rules, text, timeout) -> reply | ProviderError(kind, message)`. Two kinds: OpenAI-compatible (chat completions, `base_url` + model + key) and Anthropic (Messages API, model + key). The **Ground rules** go in the system role and the **Instruction** plus text in the user message. The text is clearly delimited from the **Instruction**.
  - **Configuration**: a TOML file in `$XDG_CONFIG_HOME/fix-in-clipboard/`. It defines `[providers.<name>]` (kind, base_url, model, api_key or api_key_env), a default **Provider**, `[prompts.<name>]` (instruction, optional provider/model), timeout, size limit and success-notification toggle. It is created with a commented default on first use, including a "fix" **Prompt**. It is validated up front, with errors that name the offending key.
  - **Original store**: one file in `$XDG_STATE_HOME/fix-in-clipboard/`, mode 0600. It is written only after a successful clipboard write and is never cleared by **Undo**.
  - **Run lock**: a per-user lock in `$XDG_RUNTIME_DIR` that is released automatically if the process dies. A second **Run** or **Undo** while it is held is refused.
  - **Notifier**: freedesktop desktop notifications. A notification failure never fails a **Run**.
  - **Run** / **Undo** orchestration takes the clipboard, **Provider** factory, notifier, configuration, clock/timeout and state paths as injected dependencies. It holds all the policy in the user stories.
- **Ground rules** are fixed in code, not user-editable (per the glossary). They require: reply with only the rewritten text, keep the original language unless the **Instruction** asks for another, keep the formatting.
- **Run** sequence: load and validate configuration, then take the lock, then read the clipboard and refuse Empty, Image, Unavailable or over-limit text. Next, call the **Provider** with a timeout and refuse an empty or whitespace-only reply. Then write the clipboard. Only after the write succeeds, save the **Original**. Every failure path leaves the clipboard untouched and notifies.
- **Reply handling:** the reply is written as-is. No post-processing such as stripping fences or quotes; the **Ground rules** handle that.
- **Exit codes:** 0 success; 2 refused (empty, image, too large, no **Original**, busy); 1 failure (configuration, **Provider**, clipboard unavailable or write failed).
- **Defaults:** timeout 30 s; size limit about 20 000 characters; success notification off.
- **Logging:** errors go to stderr (visible when run from a terminal). Clipboard text and replies are never logged. API keys are never printed, including in `list`.

## Testing Decisions

- **Good tests check external behaviour only.** They set up a clipboard state and a **Provider** response, run the command, and assert on the resulting clipboard, the **Original** store, notifications and exit code. They don't assert on internal calls or message-building details, except the parts of the wire format a real **Provider** depends on.
- **One seam: the Clipboard port.** Tests drive the **Run** / **Undo** entry point (the same function the CLI subcommands call) with an in-memory fake clipboard. The fake can hold text, be empty, hold an image, be unavailable or fail on write. Everything below the entry point is real.
- **Providers are tested through a local fake HTTP server, not a fake client.** A **Provider** configured with a `localhost` base URL exercises the real OpenAI-compatible and Anthropic request and response code. That covers success, HTTP 401/429/500, malformed JSON, empty reply and slow responses (for the timeout).
- **Configuration, Original store and lock** use real files in a temporary XDG directory set per test.
- **Notifier** is a recording fake injected at the entry point. It is the one extra injection, and it's needed because there's no notification daemon under test.
- **Covered scenarios:**
  - A successful **Run** replaces the text and saves the **Original**.
  - Each refusal and failure leaves the clipboard and **Original** untouched and notifies with the cause.
  - **Undo** after a **Run** restores, a second **Undo** still restores, and **Undo** with no **Original** is refused.
  - A failed **Run** after a successful one keeps the earlier **Original**.
  - A busy lock refuses the second **Run**.
  - Non-ASCII round-trips intact.
  - Configuration errors name the key.
  - Exit codes match.
- **The GTK clipboard adapter is tested manually** with a checklist in a real GNOME 46 Wayland session from a real **Shortcut**. It covers read text, read image (refused), empty, write-then-paste immediately into a native Wayland app and an Xwayland app, and Xwayland disabled. It can't be automated in CI without a GNOME session.
- **Prior art:** none, the codebase is greenfield. The ADR 0002 prototype is the reference behaviour for the manual checklist.

## Out of Scope

- KDE Plasma support: still open per ADR 0002. The Clipboard port is where it will plug in.
- X11 sessions (ADR 0001).
- Selecting, copying or pasting for the user, or simulating keystrokes (ADR 0001).
- Writing GNOME custom keybindings automatically (only printing them).
- A GUI or settings window, and a tray icon.
- Streaming replies, multi-turn conversations, or keeping history beyond the single **Original**.
- Image or rich-text (HTML) clipboard content: plain text only.
- Primary selection (middle-click paste).
- Windows Copilot as a **Provider** (ADR 0001).
- Packaging for distributions (deb, Flatpak, Snap); a simple pip/pipx-installable package is enough.

## Further Notes

- **Seams not yet confirmed:** the seams above are a proposal. The user should confirm that one Clipboard port plus a fake HTTP **Provider** server matches their expectations before implementation is split into issues.
- **Flatpak sandboxing** would interfere with Xwayland clipboard access. This is one reason a plain user install is preferred.
- **Cost:** ADR 0002 measured about 150–180 ms per process, not counting the **Provider**. This is acceptable for a **Shortcut**.
- **Possible glossary gaps** for `/domain-modeling`: "Refusal" (a **Run** that didn't start because of clipboard state) and "Configuration". They are used here in their plain meaning.
