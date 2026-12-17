"""Translate HELM CLI-style run entries into the evaluation request contract."""

from collections.abc import Mapping
from typing import Any

from magnet_evals.errors import RequestValidationError
from magnet_evals.jsonutil import find_secret_paths


def helm_request_fields(data: Mapping[str, Any]) -> dict[str, Any]:
    """Extract one concrete model binding while retaining native run expanders."""
    common = dict(data)
    config = common.pop("helm_config")
    if not isinstance(config, Mapping):
        raise RequestValidationError("helm_config must be an object")
    if common.get("engine", "helm") != "helm":
        raise RequestValidationError("helm_config requires engine helm")
    common["engine"] = "helm"
    extra = config.keys() - {
        "run_entries",
        "max_eval_instances",
        "num_train_trials",
        "plugins",
    }
    if extra:
        raise RequestValidationError(f"unknown helm_config fields: {sorted(extra)}")
    entries = config.get("run_entries")
    if (
        not isinstance(entries, list)
        or len(entries) != 1
        or not isinstance(entries[0], str)
        or not entries[0].strip()
    ):
        raise RequestValidationError(
            "helm_config.run_entries must contain one HELM run entry"
        )

    name, _, args = entries[0].strip().partition(":")
    native_binding = {}
    expanders = []
    seen = set()
    for arg in args.split(",") if args else ():
        key, separator, value = arg.partition("=")
        if not separator or not key or key != key.strip() or key in seen:
            raise RequestValidationError(
                "HELM run-entry arguments must have unique key=value pairs"
            )
        seen.add(key)
        if find_secret_paths({key: value}):
            raise RequestValidationError(
                "HELM credentials belong in the execution environment"
            )
        if key in {"model", "model_deployment"}:
            if not value or value != value.strip():
                raise RequestValidationError(
                    f"HELM run entry requires a concrete {key}"
                )
            native_binding[key] = value
        else:
            expanders.append(arg)
    task = f"{name}:{','.join(expanders)}" if expanders else name
    if "task" in common and common["task"] != task:
        raise RequestValidationError("conflicting HELM task declarations")
    common["task"] = task

    bindings = common.get("models", [])
    if not isinstance(bindings, list) or len(bindings) > 1:
        raise RequestValidationError(
            "the HELM adapter supports one primary binding per request"
        )
    if bindings and not isinstance(bindings[0], Mapping):
        raise RequestValidationError("the HELM primary binding must be an object")
    binding = dict(bindings[0]) if bindings else {"role": "primary"}
    if binding.get("role") != "primary":
        raise RequestValidationError("the HELM model binding must use role='primary'")
    model = native_binding.get("model", binding.get("model"))
    if not isinstance(model, str) or "/" not in model:
        raise RequestValidationError(
            "HELM requires a concrete model in the run entry or primary binding"
        )
    if binding.get("model", model) != model:
        raise RequestValidationError("conflicting HELM primary model declarations")
    common["models"] = [{**binding, "model": model}]

    for target, incoming in (
        (
            "task_options",
            {
                k: config[k]
                for k in ("max_eval_instances", "num_train_trials")
                if k in config
            },
        ),
        (
            "engine_options",
            {
                **({"plugins": config["plugins"]} if "plugins" in config else {}),
                **(
                    {"model_deployment": native_binding["model_deployment"]}
                    if "model_deployment" in native_binding
                    else {}
                ),
            },
        ),
    ):
        existing = common.get(target, {})
        if not isinstance(existing, Mapping):
            raise RequestValidationError(f"{target} must be an object")
        for key in existing.keys() & incoming.keys():
            if existing[key] != incoming[key]:
                raise RequestValidationError(
                    f"conflicting HELM declarations for {target}.{key}"
                )
        common[target] = {**existing, **incoming}
    return common
