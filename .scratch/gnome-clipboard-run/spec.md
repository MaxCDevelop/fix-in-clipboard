# Spec: Run and Undo on GNOME

Status: ready-for-agent

## Problem Statement

When I write text anywhere on my GNOME desktop (a chat window, a browser form, a terminal, an email), I want to fix its grammar or rewrite it with an LLM without leaving that app. Today I have to copy the text, switch to a chat UI, paste it with an explanation of what I want, wait, copy the answer, switch back and paste. That costs time and focus. Also, I can't easily reuse my own wordings of what I want ("fix grammar", "make it more formal", "translate to English") across apps.

Wayland makes the obvious tricks unreliable. Simulating Ctrl+C/Ctrl+V needs root or extra setup and can paste into the wrong window. Background programs can't grab global keys. On GNOME, a process without a focused window can't even reach the Wayland clipboard (ADR 0001, ADR 0002).

## Solution

`fix-in-clipboard` is a command that runs once and exits. I bind it to a GNOME custom **Shortcut**, one per **Prompt**. I copy text myself and press the **Shortcut**. The command reads the clipboard and sends the text to the **Model** of my configured **Provider** with the **Prompt**'s **Instruction** and the fixed **Ground rules**. A **Run** ends in one of three ways:

- **Success**: the clipboard text is replaced by the reply, and I paste it myself.
- **Nothing to change**: the reply is the same as my text; the clipboard is untouched and I get a "nothing to change" notification.
- **Failure**: the **Provider** fails or the reply is unusable; the clipboard is left exactly as it was and I get a notification saying why.

A separate **Undo** **Shortcut** steps back through my successful **Runs** one at a time, putting each **Original** back. Once I copy something else, or log out, the **Originals** are gone.

On GNOME the clipboard is accessed through GTK 3 forced onto Xwayland, as decided in ADR 0002. The tool never selects, copies or pastes for me (ADR 0001).

## User Stories

### Run

1. As a desktop user, I want to press a **Shortcut** after copying text, so that the clipboard holds an LLM rewrite of that text without me opening another app.
2. As a desktop user, I want the clipboard to hold only the rewritten text after a **Run**, so that a normal paste inserts it with no extra commentary.
3. As a desktop user, I want the rewrite to keep the language of my text unless the **Instruction** says otherwise, so that a German message stays German when I only ask for a grammar fix.
4. As a desktop user, I want the rewrite to keep my formatting (line breaks, lists, indentation, Markdown), so that pasted text looks like what I copied.
5. As a desktop user, I want a **Run** whose reply equals my text to leave the clipboard untouched and notify me "nothing to change", so that I know the text was already fine and nothing was replaced.
6. As a desktop user, I want non-ASCII text (umlauts, emoji, CJK) to round-trip without corruption, so that rewrites work in any language.
7. As a desktop user, I want the clipboard write to be complete before the command exits, so that my paste works reliably right after the **Run** (ADR 0002: wait for mutter's selection request, capped at about 1 s).
8. As a desktop user, I want an optional notification when a **Run** succeeds, so that I know the clipboard is ready to paste. It should be off by default to avoid noise.

### Prompts

9. As a desktop user, I want to define several named **Prompts** (such as "fix", "formal", "translate-en"), so that I can apply different rewrites with different **Shortcuts**.
10. As a desktop user, I want to edit the **Instruction** of a **Prompt** in a plain-text configuration file, so that I can tune how the LLM rewrites my text.
11. As a desktop user, I want a ready-made "fix" **Prompt** out of the box, so that grammar and spelling fixes work before I customise anything.
12. As a desktop user, I want the **Ground rules** applied to every **Prompt** automatically, so that I don't have to repeat "reply with only the text" in each **Instruction**.

### Provider and Model

13. As a desktop user, I want to configure an OpenAI-compatible **Provider** (OpenAI, Azure OpenAI, Open WebUI, LiteLLM) by base URL, **Model** and API key, so that I can use the endpoint my company or I already have.
14. As a desktop user, I want to configure an Anthropic **Provider** by **Model** and API key, so that I can use Claude directly.
15. As a desktop user, I want to keep API keys out of the configuration file by naming an environment variable instead, so that I don't store secrets in plain text that I might share.
16. As a desktop user, I want to switch to a different **Provider** by replacing the one in my configuration, so that I can move between endpoints. Only one **Provider** and one **Model** are in use at a time, for every **Prompt**.

### Refusals and failures

17. As a desktop user, I want the command to refuse a **Run** with a notification when the clipboard is empty, so that I know nothing was sent and nothing changed.
18. As a desktop user, I want the command to refuse a **Run** when the clipboard holds an image, so that an image is never lost or replaced by unrelated text.
19. As a desktop user, I want long clipboard texts handled up to a configurable size limit and refused with a notification beyond it, so that I don't accidentally send a huge paste and pay for it.
20. As a desktop user, I want the clipboard untouched whenever a **Run** fails (network error, timeout, authentication error, rate limit, bad configuration), so that I never lose what I copied.
21. As a desktop user, I want an unusable reply (empty, or wrapped in commentary such as "Here's the corrected text:") treated as a **Failure**, so that I never paste the LLM's chatter into my message.
22. As a desktop user, I want a desktop notification that names the cause when a **Run** fails, so that I can fix my configuration or try again.
23. As a desktop user, I want a **Run** to give up after a configurable timeout, so that a hanging **Provider** doesn't leave a stray process behind.
24. As a desktop user, I want a second **Shortcut** press during a **Run** or **Undo** to be refused with a notification, so that two processes can't race and overwrite each other's results.
25. As a desktop user, I want the command to fail cleanly with a notification when Xwayland is not available, so that I understand why it doesn't work and my clipboard is untouched.

### Undo

26. As a desktop user, I want to press an **Undo** **Shortcut** after a **Run**, so that I get my **Original** text back if I don't like the rewrite.
27. As a desktop user, I want each further **Undo** to step back one more successful **Run**, so that after "fix" then "translate" the first **Undo** gives me the fixed text and the second gives me my text from before "fix".
28. As a desktop user, I want all **Originals** discarded once the clipboard no longer holds the reply of my newest successful **Run** (for example, because I copied something else), so that **Undo** never overwrites unrelated text I copied since.
29. As a desktop user, I want **Undo** to tell me when there is no **Original** to restore, so that I know nothing happened.
30. As a desktop user, I want a failed **Run** or a "nothing to change" **Run** to leave the **Originals** as they were, so that **Undo** still steps back through my earlier successful **Runs**.
31. As a desktop user, I accept that an **Undo** can't be reversed, so that the tool stays simple: there is no redo.
32. As a privacy-conscious user, I want **Originals** kept only for my current login session, readable only by me, and gone after logout or restart, so that copied text doesn't linger on disk.
33. As a privacy-conscious user, I want clipboard text never written to logs by default, so that sensitive text doesn't end up in journal files.

### Setup

34. As a desktop user, I want to see how to bind each **Prompt** and **Undo** to a GNOME custom **Shortcut** (the exact command line to paste into Settings), so that setup takes a minute.
35. As a desktop user, I want to list my configured **Prompts** and my **Provider** from the terminal, so that I can check my configuration before binding **Shortcuts**.
36. As a desktop user, I want clear errors on the terminal and in the notification for a malformed configuration (missing **Provider**, missing API key, unknown **Prompt** name), so that I can fix it without guessing.
37. As a desktop user, I want a sensible default configuration created on first use, with comments, so that I can see every option in one place.

### Maintainability

38. As a maintainer, I want the clipboard access behind one small interface, so that a KDE clipboard path (still open per ADR 0002) can be added without touching **Run** logic.
39. As a maintainer, I want the **Provider** wire formats isolated per kind (OpenAI-compatible, Anthropic), so that adding a kind doesn't touch clipboard or **Undo** logic.

## Implementation Decisions

- **Language and runtime:** Python 3 with PyGObject (GTK 3), matching the `Gtk.Clipboard` approach in ADR 0002. GTK 3 PyGObject is available on stock Ubuntu 24.04 / GNOME 46. Prefer the standard library for HTTP so there are no extra dependencies.
- **Shape (ADR 0001):** one executable with subcommands, started by a GNOME custom **Shortcut** and exiting after one **Run** or **Undo**:
  - `run <prompt-name>`: one **Run** with the named **Prompt**. This is the command line a **Shortcut** is bound to; running a **Prompt** from the terminal is not a supported way to use the tool, and nothing is built for it.
  - `undo`: **Undo**, bound to its own **Shortcut**.
  - `list`: show the **Prompts** and the **Provider** with its **Model**, without secrets.
  - `shortcuts`: print the command line to bind for each **Prompt** and for **Undo**, with brief GNOME Settings instructions. Writing GNOME keybindings automatically is out of scope.
- **Modules** (deep modules with small interfaces):
  - **Clipboard** port: `read() -> Text(str) | Empty | Image | Unavailable` and `write(text) -> ok | failed`. The GNOME adapter implements ADR 0002 exactly:
    - Set `GDK_BACKEND=x11` before GTK loads, and fail with `Unavailable` if `Gtk.init_check()` fails.
    - Read in this order: targets, then the image check, then `wait_for_text()`. Never ask for a specific MIME target.
    - After `set_text`, run a main loop until the `UTF8_STRING` selection request has been answered, capped at about 1 s. No `store()` and no fixed sleep.
  - **Provider** client: `rewrite(instruction, ground_rules, text, timeout) -> reply | ProviderError(kind, message)`. Two kinds: OpenAI-compatible (chat completions, `base_url` + model + key) and Anthropic (Messages API, model + key). The **Ground rules** go in the system role and the **Instruction** plus text in the user message. The text is clearly delimited from the **Instruction**.
  - **Reply check**: `check(text, reply) -> Usable(reply) | NothingToChange | Unusable(reason)`. Pure function, no I/O.
    - **Nothing to change** when the reply equals the clipboard text after trimming leading and trailing whitespace on both.
    - **Unusable** when the reply is empty or whitespace-only, or when it is wrapped in commentary: a whole-reply code fence or quotes that the clipboard text didn't have, or a first line that is a preamble (such as "Here's the corrected text:" / "Hier ist der korrigierte Text:") or a last line that is a sign-off (such as "Let me know if…"). The detection is deliberately conservative: a false **Failure** costs the user a retry, but pasted chatter costs a visible mistake.
    - Otherwise **Usable**; the reply is written as-is, never trimmed or edited.
    - The check is plain code only. It never makes a second request to the **Provider** (no "is this reply clean?" call to the LLM), so it adds no cost or delay.
  - **Configuration**: a TOML file in `$XDG_CONFIG_HOME/fix-in-clipboard/`. It defines one `[provider]` table (kind, base_url, model, api_key or api_key_env), `[prompts.<name>]` (instruction only), timeout, size limit and success-notification toggle. There is no per-**Prompt** **Provider** or model. It is created with a commented default on first use, including a "fix" **Prompt**. It is validated up front, with errors that name the offending key.
  - **Original store**: a stack of `(original, reply)` entries, newest on top, in one file in `$XDG_RUNTIME_DIR/fix-in-clipboard/` (a per-user tmpfs that the system empties at logout), mode 0600.
    - After a successful clipboard write in a **Run**: if the clipboard text the **Run** read is not the reply of the newest entry, clear the stack first; then push `(clipboard text, reply)`.
    - **Undo**: if the stack is empty, or the current clipboard text is not the reply of the newest entry, clear the stack and refuse with "nothing to undo". Otherwise write the newest entry's original to the clipboard and, only after the write succeeds, pop it. After the pop, the clipboard holds the reply of the entry below, so the next **Undo** chains naturally.
    - A failed or "nothing to change" **Run** never touches the stack.
  - **Lock**: a per-user lock in `$XDG_RUNTIME_DIR` that is released automatically if the process dies. A second **Run** or **Undo** while it is held is refused.
  - **Notifier**: freedesktop desktop notifications. A notification failure never fails a **Run** or **Undo**.
  - **Run** / **Undo** orchestration takes the clipboard, **Provider** factory, notifier, configuration, clock/timeout and state paths as injected dependencies. It holds all the policy in the user stories.
- **Ground rules** are fixed in code, not user-editable (per the glossary). They require: reply with only the rewritten text, keep the original language unless the **Instruction** asks for another, keep the formatting.
- **Run** sequence: load and validate configuration, then take the lock, then read the clipboard and refuse Empty, Image, Unavailable or over-limit text. Next, call the **Provider** with a timeout, then run the reply check: **Nothing to change** notifies and stops; **Unusable** fails. For a **Usable** reply, write the clipboard, and only after the write succeeds, push onto the **Original** store. Every failure path leaves the clipboard and the **Original** store untouched and notifies.
- **Exit codes:** 0 success or nothing to change; 2 refused (empty, image, too large, nothing to undo, busy); 1 failure (configuration, **Provider**, unusable reply, clipboard unavailable or write failed).
- **Defaults:** timeout 30 s; size limit about 20 000 characters; success notification off. "Nothing to change" and every refusal and failure always notify.
- **Logging:** errors go to stderr. Clipboard text and replies are never logged. API keys are never printed, including in `list`.

## Testing Decisions

- **Good tests check external behaviour only.** They set up a clipboard state and a **Provider** response, run the command, and assert on the resulting clipboard, the **Original** store, notifications and exit code. They don't assert on internal calls or message-building details, except the parts of the wire format a real **Provider** depends on.
- **One seam: the Clipboard port.** Tests drive the **Run** / **Undo** entry point (the same function the CLI subcommands call) with an in-memory fake clipboard. The fake can hold text, be empty, hold an image, be unavailable or fail on write. Tests can change the fake's text between calls to simulate the user copying something else. Everything below the entry point is real.
- **Providers are tested through a local fake HTTP server, not a fake client.** A **Provider** configured with a `localhost` base URL exercises the real OpenAI-compatible and Anthropic request and response code. That covers success, HTTP 401/429/500, malformed JSON, empty reply, commentary-wrapped reply, unchanged reply and slow responses (for the timeout).
- **The reply check** is also unit-tested directly as a table of `(text, reply) -> outcome` cases, because the commentary heuristics need many examples (German and English preambles, fences, quotes, text that legitimately starts with "Here" or ends with a colon).
- **Configuration, Original store and lock** use real files in a temporary XDG directory set per test.
- **Notifier** is a recording fake injected at the entry point. It is the one extra injection, and it's needed because there's no notification daemon under test.
- **Covered scenarios:**
  - A successful **Run** replaces the text and pushes an **Original**.
  - An unchanged reply leaves the clipboard and **Originals** untouched, notifies "nothing to change" and exits 0.
  - Each refusal and failure, including an unusable reply, leaves the clipboard and **Originals** untouched and notifies with the cause.
  - "fix" then "translate", then **Undo** twice, gives the fixed text and then the text from before "fix"; a third **Undo** is refused.
  - **Undo** after the user copied something else is refused and leaves the clipboard alone; the stack is cleared.
  - A **Run** on newly copied text clears the old stack before pushing.
  - A failed **Run** after a successful one keeps the earlier **Originals**.
  - A busy lock refuses the second **Run** or **Undo**.
  - Non-ASCII round-trips intact.
  - Configuration errors name the key.
  - Exit codes match.
- **The GTK clipboard adapter is tested manually** with a checklist in a real GNOME 46 Wayland session from a real **Shortcut**. It covers read text, read image (refused), empty, write-then-paste immediately into a native Wayland app and an Xwayland app, and Xwayland disabled. It can't be automated in CI without a GNOME session.
- **Prior art:** none in the main code, which is greenfield. The prototype on branch `prototype/gnome-clipboard` (`prototypes/gnome-clipboard/probe_PROTOTYPE.py` and `FINDINGS.md`) is the reference behaviour for the GTK adapter and the manual checklist.

## Out of Scope

- KDE Plasma support: still open per ADR 0002. The Clipboard port is where it will plug in.
- X11 sessions (ADR 0001).
- Selecting, copying or pasting for the user, or simulating keystrokes (ADR 0001).
- Running a **Prompt** from the terminal or from other programs: a **Run** is always started by a **Shortcut**.
- More than one **Provider** at a time, or a different **Provider** or **Model** per **Prompt**.
- Redo after **Undo**.
- Keeping **Originals** across logout or restart.
- Removing text from a separately installed clipboard manager's history.
- Writing GNOME custom keybindings automatically (only printing them).
- A GUI or settings window, and a tray icon.
- Streaming replies or multi-turn conversations.
- Image or rich-text (HTML) clipboard content: plain text only.
- Primary selection (middle-click paste).
- Windows Copilot as a **Provider** (ADR 0001).
- Packaging for distributions (deb, Flatpak, Snap); a simple pip/pipx-installable package is enough.

## Further Notes

- **Seams confirmed** by the user: one Clipboard port, a fake HTTP **Provider** server, and the directly tested reply check.
- **Commentary detection is a heuristic.** The patterns above are a starting set; expect to grow them from real replies. If false **Failures** turn out to be common, revisit before loosening the **Ground rules**.
- **Flatpak sandboxing** would interfere with Xwayland clipboard access. This is one reason a plain user install is preferred.
- **Cost:** ADR 0002 measured about 150–180 ms per process, not counting the **Provider**. This is acceptable for a **Shortcut**.
- **Refusal** is now a glossary term: a **Run** or **Undo** that stops before anything is sent or changed. The spec's "refuse" and exit code 2 mean exactly that.
