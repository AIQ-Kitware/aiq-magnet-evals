"""Deterministic OpenAI-compatible chat-completions endpoint for the examples.

Engine-free and local, so the OLMo Eval and Inspect agent/tool examples
exercise a real HTTP endpoint without external services or credentials. The
first request in a conversation asks for ``tool_name`` with ``{"value": 2}``;
once a tool result is present it answers "4".

Run it standalone::

    python -m magnet_evals.examples.chat_server --port_file port.txt \\
        [--port 0] [--tool_name aiq_example_double]

and point a model binding's ``provider_options.base_url`` at
``http://127.0.0.1:<port>/v1``.
"""

from __future__ import annotations

import contextlib
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Generator

DEFAULT_TOOL = "aiq_example_double"


def _handler(tool_name: str) -> type[BaseHTTPRequestHandler]:
    class DeterministicChatHandler(BaseHTTPRequestHandler):
        calls = 0

        def do_POST(self) -> None:
            size = int(self.headers["Content-Length"])
            request = json.loads(self.rfile.read(size))
            type(self).calls += 1
            if not any(
                message.get("role") == "tool" for message in request["messages"]
            ):
                message = {
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": f"call_{type(self).calls}",
                            "type": "function",
                            "function": {"name": tool_name, "arguments": '{"value":2}'},
                        }
                    ],
                }
                finish_reason = "tool_calls"
            else:
                message = {"role": "assistant", "content": "4"}
                finish_reason = "stop"
            body = json.dumps(
                {
                    "id": f"chatcmpl-example-{type(self).calls}",
                    "object": "chat.completion",
                    "created": int(time.time()),
                    "model": request["model"],
                    "choices": [
                        {"index": 0, "message": message, "finish_reason": finish_reason}
                    ],
                    "usage": {
                        "prompt_tokens": 5,
                        "completion_tokens": 2,
                        "total_tokens": 7,
                    },
                }
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            pass

    return DeterministicChatHandler


@contextlib.contextmanager
def chat_server(
    tool_name: str = DEFAULT_TOOL, port: int = 0
) -> Generator[int, None, None]:
    """Serve the deterministic example model on loopback in a background thread.

    Args:
        tool_name: Tool name used by the scripted model for its tool call.
        port: Loopback port to listen on. Zero selects a free port.

    Yields:
        The bound port while the background server is running.
    """
    server = ThreadingHTTPServer(("127.0.0.1", port), _handler(tool_name))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server.server_port
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def main(argv: list[str] | None = None) -> int:
    """Launch the example command with CLI dependencies loaded on demand.

    Args:
        argv: Arguments after the program name. Omit to read the process arguments.

    Returns:
        The example command's exit status.
    """
    from magnet_evals.cli.chat_server_cli import main as cli_main

    return cli_main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
