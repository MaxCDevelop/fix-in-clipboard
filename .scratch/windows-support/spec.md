# Spec: Windows support

Status: needs-triage

> Draft seed. Flesh out with `/grill-with-docs` before writing issues.

## Feature request (as given)

Make fix-in-clipboard work on Windows as well.

## Problem Statement

fix-in-clipboard only runs on GNOME Wayland. People who also work on Windows (for example on a work laptop) can't use the same **Prompts** and workflow there.

## What already carries over

The platform-neutral core: **Provider** clients, **Reply check**, **Configuration** parsing, **Prompts** and the **Run**/**Refusal** logic. The **Clipboard** port was built as the place where new platforms plug in.

## What is GNOME/Linux-specific today

- **Clipboard** adapter: GTK 3 through Xwayland (ADR 0002).
- **Shortcuts**: GNOME custom keybindings start the command; `shortcuts` prints GNOME instructions.
- **Original store**: `$XDG_RUNTIME_DIR` (tmpfs, emptied at logout), mode 0600.
- **Configuration** location: `$XDG_CONFIG_HOME`.
- **Lock** (one process at a time): check whether it uses POSIX-only calls.
- **Notifier**: desktop notifications on GNOME.
- **API key source**: `api_key_command` defaults to `secret-tool` (GNOME keyring).
- **Install**: pipx with `--system-site-packages` for system PyGObject.

## Conflicts with existing decisions

- **ADR 0001** says "Wayland-only" and names GNOME/KDE. Windows support needs it amended or a new ADR.
- **Spec Out of Scope**: "A GUI or settings window, and a tray icon." On Windows there is no built-in way to bind a global key to a command except via `.lnk` shortcut keys (limited to Ctrl+Alt+key, slow), so a small resident hotkey listener may be needed. That reopens "a background program that listens for the key combination itself", which ADR 0001 rejected only because of Wayland.

## Open questions for grilling

- **Shortcut** on Windows: `.lnk` hotkeys, AutoHotkey, PowerToys Keyboard Manager, or our own resident listener (`RegisterHotKey`)? Is a resident process acceptable?
- Clipboard adapter: `pywin32`, `ctypes` on the Win32 clipboard API, or a library like `pyperclip`? How do we detect "holds an image" for the **Refusal**?
- Where do **Originals** live, given there is no per-login tmpfs? `%TEMP%` cleared at logon? In-memory if a resident process exists? Do we still promise "discarded at logout"?
- Config location: `%APPDATA%\fix-in-clipboard\`?
- Notifications: Windows toast (which library)?
- API key source: Windows Credential Manager (`cmdkey`/`keyring` library) as the default for `api_key_command`, or a new `api_key_keyring` option?
- Packaging: pipx, a single `.exe` (PyInstaller), winget? Who is the user: a developer with Python, or anyone?
- Which Windows versions: 10 and 11 only?
- How is it tested: CI on a Windows runner, manual checks only?
- Is fast mode (`.scratch/fast-mode/`) in scope for Windows, since simulated keys are easy there?
- Does this make the glossary's "desktop **Shortcut**" wording need a platform-neutral rewrite?

## Out of Scope (proposed, to confirm)

- macOS.
- WSL-only setups (the tool would run natively on Windows).
