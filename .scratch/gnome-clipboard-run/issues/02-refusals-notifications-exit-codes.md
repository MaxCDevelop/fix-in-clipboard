# 02: Refusals, notifications and exit codes

**What to build:** The user is told what happened. Desktop notifications (freedesktop) are added, plus the exit codes from the spec. A **Run** is a **Refusal** when the clipboard is empty, holds an image, holds more text than the configurable size limit, or Xwayland is unavailable: nothing is sent, the clipboard is untouched, and a notification says why. A success notification exists but is off by default.

See spec: user stories 8, 17, 18, 19, 25; Implementation Decisions: Notifier, Run sequence, Exit codes, Defaults.

**Blocked by:** 01

**Status:** resolved

- [x] Notifier is injected at the entry point; tests use a recording fake; a notification failure never fails a **Run**
- [x] Empty clipboard → **Refusal**, notification, exit 2, clipboard untouched, **Provider** not called
- [x] Image in clipboard → **Refusal**, notification, exit 2, clipboard untouched
- [x] Text over the size limit (default about 20 000 characters, configurable) → **Refusal**, notification, exit 2
- [x] Xwayland unavailable (`Gtk.init_check()` fails) → notification, exit 1, clipboard untouched
- [x] Clipboard write fails → notification, exit 1
- [x] Success exits 0; success notification is off by default and can be turned on in the configuration
- [x] Clipboard text and replies are never logged
- [x] Manual checklist on GNOME 46 extended: empty clipboard, image in clipboard, Xwayland disabled

## Comments

- 2026-12-17: Implemented in commit 790322f; acceptance tests pass. Marked resolved.
