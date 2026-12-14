"""Measurement identity construction."""

from __future__ import annotations

import importlib.util
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from magnet_evals.contracts import EvaluationRequest, MeasurementIdentity
from magnet_evals.jsonutil import (
    SECRET_NAME_FIELDS,
    normalize_json_object,
    sha256_file,
    sha256_json,
)

# v2: resolved content digests (``identity_facts``) and adapter source identity
# participate in the digest; v1 hashed neither.
# v3: operational request fields (endpoint URLs, required secret names) no
# longer participate; they change how a measurement is reached, not what it is.
IDENTITY_ALGORITHM = "aiq-evals-measurement-v3+sha256"


def _without_path(value: Any, path: Sequence[str]) -> Any:
    """Remove a nested key without modifying the input.

    Args:
        value: Input whose nested mapping may contain the key.
        path: Mapping keys to traverse, ending with the key to remove.

    Returns:
        The value with the requested key absent. Unaffected branches are shared.
    """
    if not path or not isinstance(value, Mapping) or path[0] not in value:
        return value
    head, rest = path[0], path[1:]
    copied = dict(value)
    if rest:
        copied[head] = _without_path(copied[head], rest)
    else:
        del copied[head]
    return copied


def _without_empty_mappings(value: Any) -> Any:
    """Prune empty option blocks throughout the input.

    An empty block configures the same thing as an absent one, for example
    after an endpoint URL is removed.

    Args:
        value: JSON-shaped input to collapse.

    Returns:
        The input with empty mapping entries omitted, including entries made empty by
        the cleanup.
    """
    if isinstance(value, Mapping):
        pruned = {key: _without_empty_mappings(item) for key, item in value.items()}
        return {
            key: item
            for key, item in pruned.items()
            if not (isinstance(item, Mapping) and not item)
        }
    if isinstance(value, (list, tuple)):
        return [_without_empty_mappings(item) for item in value]
    return value


def _without_secret_names(value: Any) -> Any:
    """Remove credential declarations before computing identity.

    Args:
        value: JSON-shaped data that may contain credential declarations.

    Returns:
        The data with ``required_secrets`` keys removed throughout.
    """
    if isinstance(value, Mapping):
        return {
            key: _without_secret_names(item)
            for key, item in value.items()
            if str(key) not in SECRET_NAME_FIELDS
        }
    if isinstance(value, (list, tuple)):
        return [_without_secret_names(item) for item in value]
    return value


def identity_request(
    request: EvaluationRequest,
    operational_request_paths: Sequence[Sequence[str]] = (),
) -> dict[str, Any]:
    """The request as a measurement input, without its operational fields.

    Credential names (every ``required_secrets`` list, wherever the request
    allows one) say which credentials a run needs, and endpoint URLs say where
    a model is reached: a model binding's ``provider_options.base_url``, plus
    any engine-specific location an adapter declares in
    ``operational_request_paths`` (e.g. OLMo's
    ``engine_options.harness_config.provider.base_url``). None of them changes
    what is measured: the model's identity is its ``revision``/``cache_token``,
    which a reusable identity requires anyway.

    Args:
        request: Evaluation request whose scientific inputs determine measurement
            identity.
        operational_request_paths: Extra request fields, identified by nested keys, that
            an adapter treats as runtime settings.

    Returns:
        Request data suitable for hashing without operational fields.
    """
    data = _without_secret_names(request.to_dict())
    data["models"] = [
        _without_path(binding, ("provider_options", "base_url"))
        for binding in data["models"]
    ]
    for path in operational_request_paths:
        data = _without_path(data, tuple(path))
    return _without_empty_mappings(data)


def adapter_source_digest(package: str | None) -> str:
    """Digest every Python source file of an adapter package.

    Pre-release adapter implementation identity: any change to the adapter or
    its normalizer yields a new measurement identity, so cached results are not
    reused across adapter semantics that a hand-maintained version string might
    fail to capture. This is deliberately conservative (cosmetic edits also
    invalidate reuse).

    Args:
        package: Importable package containing the adapter implementation.

    Returns:
        Digest of the relative filenames and contents of the adapter's Python sources.
    """
    if not package:
        raise ValueError("adapter_source_digest needs a package name")
    spec = importlib.util.find_spec(package)
    if spec is None or not spec.submodule_search_locations:
        raise ValueError(f"{package!r} is not an importable package")
    root = Path(next(iter(spec.submodule_search_locations)))
    entries = [
        [path.relative_to(root).as_posix(), sha256_file(path)]
        for path in sorted(root.rglob("*.py"))
    ]
    return sha256_json(entries)


def _unknown_identity_reasons(
    request: EvaluationRequest,
    resolved_facts: Mapping[str, Any],
    identity_facts: Mapping[str, Any],
) -> tuple[str, ...]:
    reasons: list[str] = []
    if not request.task_revision and not identity_facts.get("task_source_sha256"):
        reasons.append("task revision/source content is unknown")
    if not request.data_revision:
        reasons.append("data revision is unknown")
    for model in request.models:
        reasons.extend(
            f"model role {model.role!r}: {reason}"
            for reason in model.identity_unknown_reasons
        )
        if not (model.revision or model.cache_token):
            reasons.append(
                f"model role {model.role!r} has no immutable revision/cache token"
            )
    if not resolved_facts.get("engine_revision") and not resolved_facts.get(
        "engine_version"
    ):
        reasons.append("native engine revision/version is unknown")
    extra = resolved_facts.get("identity_unknown_reasons") or []
    if isinstance(extra, Sequence) and not isinstance(extra, (str, bytes)):
        reasons.extend(str(item) for item in extra)
    return tuple(dict.fromkeys(reasons))


def measurement_inputs(
    request: EvaluationRequest,
    *,
    adapter_version: str,
    engine_version: str | None,
    native_config: Mapping[str, Any],
    resolved_facts: Mapping[str, Any],
    identity_facts: Mapping[str, Any] | None = None,
    operational_native_paths: Sequence[Sequence[str]] = (),
    operational_request_paths: Sequence[Sequence[str]] = (),
) -> dict[str, Any]:
    """Build the canonical scientific inputs to the measurement.

    Operational context (paths, credentials, worker interpreter, timeout) is
    intentionally absent. MAGNET metric selection/evidence policy is also absent.

    ``resolved_facts`` is informational and may contain machine-specific paths;
    only ``engine_revision`` is taken from it. ``identity_facts`` is the explicit,
    path-free subset of resolution results (content digests, adapter source
    identity) that affects the measurement. ``operational_native_paths`` names
    keys of ``native_config`` that carry operational request fields (e.g. an
    adapter's copy of the endpoint URL); they are left out like the request's.

    Args:
        request: Evaluation request whose identity-bearing fields describe the work.
        adapter_version: Adapter revision label included in the measurement.
        engine_version: Observed engine version, when available.
        native_config: Resolved settings sent to the engine.
        resolved_facts: Resolution diagnostics used here to obtain the engine revision.
        identity_facts: Extra path-independent facts that distinguish measurements.
        operational_native_paths: Nested native config keys to remove from identity.
        operational_request_paths: Adapter-specific request keys to remove from
            identity.

    Returns:
        The data to hash for the measurement identity.
    """
    # Adapters may copy request parts verbatim (OLMo keeps harness_config), so
    # the same operational rules apply to native_config: no credential-name
    # list at any depth, no declared endpoint copies, no emptied blocks.
    native_config = _without_secret_names(native_config)
    for path in operational_native_paths:
        native_config = _without_path(native_config, tuple(path))
    native_config = _without_empty_mappings(native_config)
    return normalize_json_object(
        {
            "identity_schema": 3,
            "engine": request.engine,
            "adapter_version": adapter_version,
            "engine_version": engine_version,
            "engine_revision": resolved_facts.get("engine_revision"),
            "request": identity_request(request, operational_request_paths),
            "native_config": dict(native_config),
            "identity_facts": dict(identity_facts or {}),
        }
    )


def build_measurement_identity(
    request: EvaluationRequest,
    *,
    adapter_version: str,
    engine_version: str | None,
    native_config: Mapping[str, Any],
    resolved_facts: Mapping[str, Any],
    identity_facts: Mapping[str, Any] | None = None,
    operational_native_paths: Sequence[Sequence[str]] = (),
    operational_request_paths: Sequence[Sequence[str]] = (),
) -> MeasurementIdentity:
    inputs = measurement_inputs(
        request,
        adapter_version=adapter_version,
        engine_version=engine_version,
        native_config=native_config,
        resolved_facts=resolved_facts,
        identity_facts=identity_facts,
        operational_native_paths=operational_native_paths,
        operational_request_paths=operational_request_paths,
    )
    reasons = _unknown_identity_reasons(request, resolved_facts, identity_facts or {})
    return MeasurementIdentity(
        algorithm=IDENTITY_ALGORITHM,
        digest=sha256_json(inputs),
        reusable=not reasons,
        unknown_reasons=reasons,
    )
