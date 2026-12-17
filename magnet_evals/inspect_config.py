"""Translate a serializable Inspect call into the existing request contract."""

from collections.abc import Mapping
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from magnet_evals.errors import RequestValidationError
from magnet_evals.jsonutil import find_secret_paths


_GENERATION_OPTIONS = {"temperature", "top_p", "top_k", "max_tokens", "stop_seqs", "seed"}
_CREDENTIAL_HEADERS = {"authorization", "proxy-authorization", "cookie", "set-cookie"}


def _check_headers(value: Any) -> None:
    if isinstance(value, Mapping):
        for key, child in value.items():
            if str(key).lower() in _CREDENTIAL_HEADERS:
                raise RequestValidationError("Inspect credentials belong in the execution environment")
            _check_headers(child)
    elif isinstance(value, (list, tuple)):
        for child in value:
            _check_headers(child)


def _mapping(value: Any, label: str) -> dict[str, Any]:
    if not isinstance(value, Mapping):
        raise RequestValidationError(f"{label} must be an object")
    return dict(value)


def _merge(base: dict, supplied: dict, label: str) -> dict:
    for key in base.keys() & supplied.keys():
        if base[key] != supplied[key]:
            raise RequestValidationError(f"conflicting Inspect declarations for {label}.{key}")
    return {**base, **supplied}


def inspect_request_fields(data: Mapping[str, Any]) -> dict[str, Any]:
    """Canonicalize a single-task Inspect call without importing Inspect.

    The translation preserves the existing wire representation and cache key.
    Run-owned controls and scientific option validation still belong to the
    existing Inspect adapter.
    """
    common = dict(data)
    _check_headers(common)
    if common.get("engine", "inspect_ai") != "inspect_ai":
        raise RequestValidationError("inspect_config requires engine inspect_ai")
    common["engine"] = "inspect_ai"
    native = _mapping(common.pop("inspect_config"), "inspect_config")
    task = native.pop("tasks", common.get("task"))
    if not isinstance(task, str) or not task.strip():
        raise RequestValidationError("inspect_config.tasks must identify one Inspect task")
    common = _merge(common, {"task": task}, "task")
    common["task_options"] = _merge(
        _mapping(common.get("task_options", {}), "task_options"),
        _mapping(native.pop("task_args", {}), "inspect_config.task_args"),
        "task_args",
    )

    supplied = common.get("models", [])
    if not isinstance(supplied, list):
        raise RequestValidationError("models must be a JSON list")
    bindings = {}
    for entry in supplied:
        binding = _mapping(entry, "model binding")
        role = binding.get("role")
        if not isinstance(role, str) or not role.strip():
            raise RequestValidationError("a common Inspect model binding requires a role")
        if role in bindings:
            raise RequestValidationError(f"duplicate model role {role!r}")
        bindings[role] = binding
    models = _mapping(native.pop("model_roles", {}), "inspect_config.model_roles")
    if "primary" in models:
        raise RequestValidationError("Inspect primary model belongs in inspect_config.model")
    if "model" in native:
        models = {"primary": native.pop("model"), **models}
    for role, name in models.items():
        provider, slash, model = name.partition("/") if isinstance(name, str) else ("", "", "")
        if not (slash and provider and model):
            raise RequestValidationError(f"Inspect model for {role!r} must use provider/model")
        existing = bindings.get(role, {})
        if existing:
            existing_model, existing_provider = existing.get("model"), existing.get("provider")
            if not isinstance(existing_model, str):
                raise RequestValidationError(f"Inspect binding for {role!r} requires a model")
            if existing_provider and "/" not in existing_model:
                existing_model = f"{existing_provider}/{existing_model}"
            if existing_model != name:
                raise RequestValidationError(f"conflicting Inspect model for role {role!r}")
        else:
            bindings[role] = {
                "role": role, "model": name if "/" in model else model, "provider": provider
            }
    if "primary" not in bindings:
        raise RequestValidationError("inspect_config requires a primary model")
    args = _mapping(native.pop("model_args", {}), "inspect_config.model_args")
    if "model_base_url" in native:
        args = _merge(args, {"base_url": native.pop("model_base_url")}, "model_args")
    primary = bindings["primary"]
    provider_options = _merge(
        _mapping(primary.get("provider_options", {}), "provider_options"), args, "model_args"
    )
    primary["provider_options"] = provider_options
    base_url = provider_options.get("base_url")
    if isinstance(base_url, str):
        try:
            url = urlsplit(base_url)
        except ValueError as ex:
            raise RequestValidationError("invalid Inspect model base URL") from ex
        if url.username is not None or find_secret_paths(dict(parse_qsl(url.query))):
            raise RequestValidationError("Inspect endpoint credentials belong in the execution environment")
    common["models"] = [primary, *(b for role, b in bindings.items() if role != "primary")]

    engine = _mapping(common.get("engine_options", {}), "engine_options")
    for key in ("registration_modules", "log_format"):
        if key in native:
            engine = _merge(engine, {key: native.pop(key)}, "engine_options")
    generation = _mapping(common.get("generation", {}), "generation")
    options = _mapping(engine.get("eval_options", {}), "engine_options.eval_options")
    native_generation = {
        key: native.pop(key) for key in native.keys() & _GENERATION_OPTIONS
        if key not in options
    }
    common["generation"] = _merge(generation, native_generation, "generation")
    options = _merge(options, native, "inspect_config")
    if options:
        engine["eval_options"] = options
    common["engine_options"] = engine
    return common
