"""Standalone CLI for the deterministic example endpoint."""

from __future__ import annotations

import threading
from pathlib import Path

import kwconf

from magnet_evals.cli._config import _cli_args
from magnet_evals.examples.chat_server import DEFAULT_TOOL, chat_server


class ChatServerCLI(kwconf.Config):
    """Serve the deterministic OpenAI-compatible example endpoint."""

    __prog__ = "python -m magnet_evals.examples.chat_server"

    port_file: str | None = kwconf.Value(
        None, parser=str, help="Write the bound port here once serving."
    )
    port: int = kwconf.Value(0, type=int, help="Port to bind (0 picks a free one).")
    tool_name: str = kwconf.Value(
        DEFAULT_TOOL, parser=str, help="Tool the first reply asks to call."
    )


def main(argv: list[str] | None = None) -> int:
    args = _cli_args(ChatServerCLI, True if argv is None else argv, {})
    with chat_server(args.tool_name, args.port) as port:
        if args.port_file is not None:
            Path(args.port_file).write_text(str(port))
        print(f"serving on http://127.0.0.1:{port}/v1", flush=True)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            pass
    return 0
