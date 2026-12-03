"""Shared parsing settings for public kwconf commands."""

from __future__ import annotations

from typing import Any, Sequence, TypeVar, cast

import kwconf

_ConfigT = TypeVar("_ConfigT", bound=kwconf.Config)


def _cli_args(
    cls: type[_ConfigT],
    argv: Sequence[str] | str | bool | None,
    kwargs: dict[str, Any],
) -> _ConfigT:
    # kwconf 0.12.0 declares the return as Config, even for a subclass.
    config_cls = cast(type[kwconf.Config], cls)
    config = config_cls.cli(argv=argv, data=kwargs, strict=True, special_options=False)
    return cast(_ConfigT, config)
