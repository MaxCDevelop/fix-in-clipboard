"""GNOME adapter for the Clipboard port: GTK 3 forced onto Xwayland (ADR 0002).

GNOME Wayland only gives the clipboard to the focused window, and a process
started by a Shortcut has none. Mutter serves the clipboard to Xwayland clients
without focus, so GTK is loaded with GDK_BACKEND=x11.

Not covered by automated tests: it needs a real GNOME session. See
docs/manual-checklist.md.
"""

from __future__ import annotations

import os
from typing import Any

from fix_in_clipboard.clipboard import Empty, Image, ReadResult, Text, Unavailable

# How long to keep serving a written text before giving up on mutter fetching it.
SERVE_CAP_MS = 1000
# Grace period after answering the request, so the reply is flushed before exit.
AFTER_SERVED_MS = 10

XWAYLAND_UNAVAILABLE = "Xwayland is not available (GTK could not open the X display)"


def gtk_problem() -> str | None:
    """Why GTK 3 for Python can't be loaded, with the fix; None if it can.

    Doesn't open a display, so `list` can check it from any terminal.
    """
    try:
        import gi

        gi.require_version("Gtk", "3.0")
        gi.require_version("Gdk", "3.0")
    except (ImportError, ValueError) as e:
        return f"GTK 3 for Python (PyGObject) can't be loaded: {e}. {gtk_fix()}"
    return None


def gtk_fix() -> str:
    """The fix for a missing PyGObject, worded for the Python running now."""
    import sys

    python = f"Python {sys.version_info.major}.{sys.version_info.minor} ({sys.executable})"
    return (
        f"This runs on {python}. PyGObject comes from the system, so install it"
        " with the system Python and system packages:"
        " `sudo apt install python3-gi gir1.2-gtk-3.0`, then"
        " `pipx uninstall fix-in-clipboard &&"
        " pipx install --system-site-packages --python /usr/bin/python3 <source folder>`."
    )


class GnomeClipboard:
    def __init__(self) -> None:
        self._gtk: Any = None
        self._clipboard: Any = None
        self._unavailable: Unavailable | None = None

    def _init(self) -> bool:
        if self._clipboard is not None:
            return True
        if self._unavailable is not None:
            return False
        # Must be set before GTK loads, or GDK picks the Wayland backend.
        os.environ["GDK_BACKEND"] = "x11"
        try:
            import gi

            gi.require_version("Gtk", "3.0")
            gi.require_version("Gdk", "3.0")
            from gi.repository import Gdk, GLib, Gtk
        except (ImportError, ValueError) as e:
            self._unavailable = Unavailable(
                f"GTK 3 for Python (PyGObject) can't be loaded: {e}. {gtk_fix()}"
            )
            return False
        ok = Gtk.init_check([])
        ok = ok[0] if isinstance(ok, tuple) else ok
        if not ok:
            self._unavailable = Unavailable(XWAYLAND_UNAVAILABLE)
            return False
        self._gtk = (Gdk, GLib, Gtk)
        self._clipboard = Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD)
        return True

    def read(self) -> ReadResult:
        if not self._init():
            assert self._unavailable is not None
            return self._unavailable
        cb = self._clipboard
        # Order matters (ADR 0002): targets, then image, then wait_for_text().
        # Never ask for one specific MIME target.
        has_targets, targets = cb.wait_for_targets()
        if not has_targets or not targets:
            return Empty()
        if cb.wait_is_image_available():
            return Image()
        text = cb.wait_for_text()
        if not text:
            return Empty()
        return Text(text)

    def write(self, text: str) -> bool:
        if not self._init():
            return False
        Gdk, GLib, Gtk = self._gtk
        # set_text takes a byte length; -1 means "NUL-terminated", which is
        # right for Python strings (they are passed as UTF-8).
        self._clipboard.set_text(text, -1)

        # Keep serving until mutter has fetched the text, capped at about 1 s.
        # No store(): Xwayland has no clipboard manager. No fixed sleep.
        loop = GLib.MainLoop()
        served = []

        def handle(event: Any) -> None:
            is_request = event.type == Gdk.EventType.SELECTION_REQUEST
            Gtk.main_do_event(event)
            if is_request and event.selection.target.name() not in ("TARGETS", "TIMESTAMP"):
                if not served:
                    served.append(True)
                    GLib.timeout_add(AFTER_SERVED_MS, loop.quit)

        Gdk.Event.handler_set(handle)
        GLib.timeout_add(SERVE_CAP_MS, loop.quit)
        loop.run()
        # Without a request in time the text is lost when this process exits.
        return bool(served)
