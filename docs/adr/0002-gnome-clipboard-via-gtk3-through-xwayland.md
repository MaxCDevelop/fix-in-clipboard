# Clipboard access on GNOME through GTK 3 and Xwayland

On GNOME, fix-in-clipboard reads and writes the clipboard with GTK 3's `Gtk.Clipboard`, forced onto Xwayland with `GDK_BACKEND=x11`. GNOME Wayland gives the clipboard only to the focused window, and a process started by a **Shortcut** has no window. Mutter does serve the clipboard to Xwayland clients without focus, and a prototype showed this works from a real GNOME **Shortcut** (Ubuntu 24.04, GNOME 46). The session is still Wayland: this does not undo ADR 0001's rejection of X11 support, it only borrows the X11 clipboard protocol that Xwayland bridges.

## Considered Options

- **wl-clipboard (`wl-copy` / `wl-paste`)**: not chosen. On GNOME it relies on a focus-stealing workaround (a short-lived window), which can flicker and is fragile. It adds an external binary dependency. Not tested, because GTK through Xwayland worked first.
- **A GNOME Shell extension that exposes the clipboard over D-Bus**: not chosen. It needs installing and updating for each GNOME Shell version, which is too much for a small tool.
- **GTK 4 or GTK 3 on native Wayland**: ruled out by the focus rule above.

## Consequences

- **The write must wait until it has been fetched.** After `set_text`, the process keeps a main loop running until mutter sends its `UTF8_STRING` selection request (about 15–55 ms), answers it, then exits, with a cap of about 1 s. Exiting at once, or calling `Gtk.Clipboard.store()`, loses the text, because Xwayland has no clipboard manager. A fixed sleep worked in tests but is a guess, so we don't use one.
- **Read in this order: targets, image, then `wait_for_text()`.** An empty clipboard or an image means the **Run** is refused and the clipboard is left untouched. Never ask for one specific MIME target: one source advertised `text/plain;charset=utf-8` and returned nothing for it, while `wait_for_text()` got the text through `UTF8_STRING`.
- **Xwayland is required.** GNOME 46 starts it on demand. If it is disabled, `Gtk.init_check()` fails, and the tool must fail without touching the clipboard.
- **Cost:** a whole read-and-write process takes about 150–180 ms, not counting the **Provider**.
- **KDE is still open.** It may use the same GTK path or wl-clipboard; that needs its own test.
