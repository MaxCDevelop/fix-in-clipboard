"""Test doubles and fixtures shared by the entry-point tests.

Only two things are faked: the Clipboard port and the notifier. Providers are
real clients talking to a local fake HTTP server; configuration, the Original
store and the lock use real files in a temporary XDG directory.
"""

from __future__ import annotations

import io
import json
import tempfile
import threading
import time
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable

from fix_in_clipboard.app import Environment
from fix_in_clipboard.clipboard import Empty, Image, Text, Unavailable


class FakeClipboard:
    """In-memory clipboard. Holds text, nothing, an image, or is unavailable."""

    def __init__(self, text: str | None = None) -> None:
        self.state: Text | Empty | Image | Unavailable = Text(text) if text is not None else Empty()
        self.fail_writes = False
        self.writes: list[str] = []

    def copy(self, text: str) -> None:
        """The user copies something."""
        self.state = Text(text)

    def read(self) -> Text | Empty | Image | Unavailable:
        return self.state

    def write(self, text: str) -> bool:
        if self.fail_writes or isinstance(self.state, Unavailable):
            return False
        self.writes.append(text)
        self.state = Text(text)
        return True

    @property
    def text(self) -> str | None:
        return self.state.text if isinstance(self.state, Text) else None


class RecordingNotifier:
    def __init__(self, fail: bool = False) -> None:
        self.messages: list[tuple[str, str]] = []
        self.fail = fail

    def notify(self, summary: str, body: str = "") -> None:
        self.messages.append((summary, body))
        if self.fail:
            raise RuntimeError("no notification daemon")

    @property
    def text(self) -> str:
        return "\n".join(f"{s} {b}" for s, b in self.messages)


@dataclass
class Reply:
    status: int = 200
    body: Any = None  # dict -> JSON, str/bytes -> raw
    delay: float = 0.0
    trickle: float = 0.0  # seconds between body bytes


@dataclass
class FakeServer:
    """A local HTTP server that answers every POST with the queued replies."""

    replies: list[Reply] = field(default_factory=list)
    requests: list[dict[str, Any]] = field(default_factory=list)

    def start(self) -> "FakeServer":
        server = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:  # noqa: N802
                length = int(self.headers.get("Content-Length", 0))
                raw = self.rfile.read(length)
                server.requests.append(
                    {"path": self.path, "headers": self.headers, "json": json.loads(raw)}
                )
                reply = server.replies.pop(0) if len(server.replies) > 1 else server.replies[0]
                if reply.delay:
                    time.sleep(reply.delay)
                body = reply.body
                data = json.dumps(body).encode() if isinstance(body, dict) else (
                    body.encode() if isinstance(body, str) else body or b""
                )
                try:
                    self.send_response(reply.status)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(data)))
                    self.end_headers()
                    if reply.trickle:
                        for i in range(len(data)):
                            self.wfile.write(data[i : i + 1])
                            self.wfile.flush()
                            time.sleep(reply.trickle)
                    else:
                        self.wfile.write(data)
                except (BrokenPipeError, ConnectionResetError):
                    pass

            def log_message(self, *args: Any) -> None:
                pass

        self._httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self._httpd.daemon_threads = True
        self._thread = threading.Thread(target=self._httpd.serve_forever, args=(0.02,), daemon=True)
        self._thread.start()
        return self

    @property
    def url(self) -> str:
        host, port = self._httpd.server_address[:2]
        return f"http://{host}:{port}"

    def stop(self) -> None:
        self._httpd.shutdown()
        self._httpd.server_close()


def openai_reply(content: str, finish_reason: str = "stop") -> Reply:
    return Reply(
        body={"choices": [{"index": 0, "message": {"role": "assistant", "content": content},
                           "finish_reason": finish_reason}]}
    )


def anthropic_reply(text: str, stop_reason: str = "end_turn") -> Reply:
    return Reply(
        body={"type": "message", "role": "assistant", "stop_reason": stop_reason,
              "content": [{"type": "text", "text": text}]}
    )


def openai_config(base_url: str, **extra: str) -> str:
    lines = [
        *(f"{k} = {v}" for k, v in extra.items()),
        "[provider]",
        'kind = "openai-compatible"',
        f'base_url = "{base_url}"',
        'model = "test-model"',
        'api_key = "sk-secret-test-key"',
        "",
        "[prompts.fix]",
        'instruction = "Fix grammar and spelling."',
        "",
        "[prompts.translate]",
        'instruction = "Translate to English."',
    ]
    return "\n".join(lines) + "\n"


class Workspace:
    """Temporary XDG config and runtime directories plus the two fakes."""

    def __init__(self, clipboard_text: str | None = None) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        self.config_dir = root / "config" / "fix-in-clipboard"
        self.runtime_dir = root / "runtime" / "fix-in-clipboard"
        (root / "runtime").mkdir(mode=0o700)
        self.clipboard = FakeClipboard(clipboard_text)
        self.notifier = RecordingNotifier()
        self.stderr = io.StringIO()
        self.env: dict[str, str] = {}

    def write_config(self, content: str) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        (self.config_dir / "config.toml").write_text(content, encoding="utf-8")

    def environment(self) -> Environment:
        return Environment(
            config_dir=self.config_dir,
            runtime_dir=self.runtime_dir,
            env=self.env,
            clipboard=self.clipboard,
            notifier=self.notifier,
            stderr=self.stderr,
        )

    def cleanup(self) -> None:
        self._tmp.cleanup()


def with_workspace(test: Any, clipboard_text: str | None = None) -> Workspace:
    ws = Workspace(clipboard_text)
    test.addCleanup(ws.cleanup)
    return ws


def with_server(test: Any, *replies: Reply) -> FakeServer:
    server = FakeServer(list(replies)).start()
    test.addCleanup(server.stop)
    return server


Factory = Callable[..., Any]


def fake_secret_tool(test: Any, ws: Any, key: str | None, status: int = 0) -> None:
    """Put a `secret-tool` on the Workspace's PATH that prints `key` and exits with `status`."""
    import os
    import sys

    folder = tempfile.TemporaryDirectory()
    test.addCleanup(folder.cleanup)
    script = Path(folder.name) / "secret-tool"
    body = f"import sys\nprint({key!r}, end='')\nsys.exit({status})\n" if key is not None \
        else f"import sys\nsys.exit({status})\n"
    script.write_text(f"#!{sys.executable}\n{body}")
    script.chmod(0o755)
    ws.env["PATH"] = folder.name + os.pathsep + os.environ.get("PATH", "")
