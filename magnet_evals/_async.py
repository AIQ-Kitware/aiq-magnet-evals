"""Async helpers for operations that own resources across cancellation."""

from __future__ import annotations

import asyncio
from typing import Callable, ParamSpec, TypeVar

_P = ParamSpec("_P")
_T = TypeVar("_T")


async def finish_in_thread(
    func: Callable[_P, _T],
    /,
    *args: _P.args,
    **kwargs: _P.kwargs,
) -> _T:
    """Wait for a blocking operation before its caller releases resources.

    Args:
        func: Blocking operation to run in a thread. Caller cancellation waits for it to
            finish before propagating.
        *args: Positional arguments forwarded to the operation.
        **kwargs: Keyword arguments forwarded to the operation.

    Returns:
        The operation's result when the caller was able to wait normally.
    """
    task = asyncio.create_task(asyncio.to_thread(func, *args, **kwargs))
    try:
        return await asyncio.shield(task)
    except asyncio.CancelledError:
        while not task.done():
            try:
                await asyncio.wait({task})
            except asyncio.CancelledError:
                continue
        # Observe any thread failure while preserving the caller's cancellation.
        if not task.cancelled():
            task.exception()
        raise
