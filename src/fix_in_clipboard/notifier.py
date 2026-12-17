"""Desktop notifications through the freedesktop Notifications D-Bus service."""

from __future__ import annotations

from typing import Protocol

APP_NAME = "fix-in-clipboard"


class Notifier(Protocol):
    def notify(self, summary: str, body: str = "") -> None:
        """Show a notification. May raise; callers must not let that fail a Run."""
        ...


class DesktopNotifier:
    def notify(self, summary: str, body: str = "") -> None:
        from gi.repository import Gio, GLib

        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        bus.call_sync(
            "org.freedesktop.Notifications",
            "/org/freedesktop/Notifications",
            "org.freedesktop.Notifications",
            "Notify",
            GLib.Variant(
                "(susssasa{sv}i)",
                (APP_NAME, 0, "edit-paste", summary, body, [], {}, 5000),
            ),
            None,
            Gio.DBusCallFlags.NONE,
            2000,
            None,
        )
