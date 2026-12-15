# Clipboard-only, Wayland-only, a command started by a desktop shortcut

fix-in-clipboard is a command that runs once and exits. The desktop's own custom-shortcut feature (GNOME or KDE) starts it. It reads the clipboard and writes back to it; it never selects, copies or pastes for you. We chose this because it is the only shape that works on Wayland without root access or fragile workarounds.

## Considered Options

- **Simulating Ctrl+C and Ctrl+V around the Run**: rejected. On Wayland, simulated key presses need `ydotool` or `uinput` (root or extra setup). Copy is a different key combination in terminals, and focus can move while the LLM is answering, so the text could be pasted into the wrong window.
- **A background program that listens for the key combination itself**: rejected. Wayland doesn't let ordinary programs capture global keys; the desktop has to own the Shortcut.
- **X11 support**: rejected. X11 is being phased out on both target desktops, and supporting it would double the clipboard code.
- **Windows Copilot as a Provider**: rejected. It has no public API that can be called from Linux; Azure OpenAI is covered by the OpenAI-compatible Provider.
