"""Translate a serializable Inspect call into the existing request contract."""

from collections.abc import Mapping
from typing import Any
from urllib.parse import parse_qsl, urlsplit

from magnet_evals.errors import RequestValidationError
from magnet_evals.jsonutil import find_secret_paths

_GENERATION_OPTIONS = {"temperature", "top_p", "top_k", "max_tokens", "stop_seqs", "seed"}
_CREDENTIAL_HEADERS = {"authorization", "proxy-authorization", "cookie", "set-cookie"}
_MODEL_ARGUMENT_CONTROLS = {"model", "role", "required", "default", "config", "memoize"}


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


def validate_model_args(args: Mapping[str, Any]) -> None:
    """Validate model constructor arguments before saving or passing them to Inspect."""
    _check_headers(args)
    reserved = args.keys() & _MODEL_ARGUMENT_CONTROLS
    if reserved:
        raise RequestValidationError(f"reserved Inspect model arguments: {sorted(reserved)}")
    base_url = args.get("base_url")
    if base_url is not None:
        if not isinstance(base_url, str):
            raise RequestValidationError("Inspect model base URL must be a string")
        try:
            url = urlsplit(base_url)
            query = dict(parse_qsl(url.query))
        except ValueError as ex:
            raise RequestValidationError("invalid Inspect model base URL") from ex
        if (
            url.username is not None or find_secret_paths(query)
            or {k.lower() for k in query} & {"key", "token", "signature", "sig"}
        ):
            raise RequestValidationError("Inspect endpoint credentials belong in the execution environment")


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
    model_configs: dict[str, Any] = {}
    for role, definition in models.items():
        args = {}
        if isinstance(definition, Mapping):
            unknown = definition.keys() - {"model", "args", "base_url", "config"}
            if unknown:
                raise RequestValidationError(f"unknown Inspect model fields for {role!r}: {sorted(unknown)}")
            name = definition.get("model")
            args = _mapping(definition.get("args", {}), f"model {role}.args")
            if "base_url" in definition:
                args = _merge(args, {"base_url": definition["base_url"]}, f"model {role}.args")
            if "config" in definition:
                model_configs[role] = _mapping(definition["config"], f"model {role}.config")
        else:
            name = definition
        provider, slash, model = name.partition("/") if isinstance(name, str) else ("", "", "")
        if not (slash and provider and model):
            raise RequestValidationError(f"Inspect model for {role!r} must use provider/model")
        binding = bindings.setdefault(role, {"role": role})
        declared_provider = binding.get("provider")
        if declared_provider is not None and declared_provider != provider:
            raise RequestValidationError(f"conflicting Inspect provider for role {role!r}")
        if "model" in binding:
            existing_model = binding["model"]
            if not isinstance(existing_model, str):
                raise RequestValidationError(f"Inspect binding for {role!r} requires a model")
            if declared_provider and "/" not in existing_model:
                existing_model = f"{declared_provider}/{existing_model}"
            if existing_model != name:
                raise RequestValidationError(f"conflicting Inspect model for role {role!r}")
        else:
            binding.update(model=name if "/" in model else model, provider=provider)
        if args:
            binding["provider_options"] = _merge(
                _mapping(binding.get("provider_options", {}), "provider_options"),
                args, f"model {role}.args",
            )
    if "primary" not in bindings:
        raise RequestValidationError("inspect_config requires a primary model")
    args = _mapping(native.pop("model_args", {}), "inspect_config.model_args")
    if "model_base_url" in native:
        args = _merge(args, {"base_url": native.pop("model_base_url")}, "model_args")
    primary = bindings["primary"]
    primary["provider_options"] = _merge(
        _mapping(primary.get("provider_options", {}), "provider_options"), args, "model_args"
    )
    for role, binding in bindings.items():
        if "model" not in binding:
            raise RequestValidationError(f"Inspect binding for {role!r} requires a model")
        validate_model_args(_mapping(binding.get("provider_options", {}), "provider_options"))
    common["models"] = [primary, *(b for role, b in bindings.items() if role != "primary")]

    engine = _mapping(common.get("engine_options", {}), "engine_options")
    for key in ("registration_modules", "log_format"):
        if key in native:
            engine = _merge(engine, {key: native.pop(key)}, "engine_options")
    generation = _mapping(common.get("generation", {}), "generation")
    generation = _merge(generation, model_configs.pop("primary", {}), "model.config")
    if model_configs:
        engine["role_generation"] = _merge(
            _mapping(engine.get("role_generation", {}), "engine_options.role_generation"),
            model_configs, "model_roles",
        )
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
