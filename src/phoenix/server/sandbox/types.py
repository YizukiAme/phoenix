"""
Core types for the sandbox backend system.

Zero runtime dependencies — stdlib only (D2 design decision). Safe to import
unconditionally regardless of optional extras.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Literal, Optional


class UnsupportedOperation(Exception):
    """Raised when a sandbox backend does not support a requested operation."""


@dataclass
class ConfigFieldSpec:
    """
    Describes a single key in SandboxConfig.config for a given adapter.

    Used to drive UI form rendering and server-side validation. Covers
    config keys only — not provider-level credentials (D8).
    """

    key: str
    display_name: str
    field_type: Literal["string", "integer", "boolean", "select"]
    required: bool = False
    description: str = ""
    choices: Optional[list[str]] = None


@dataclass
class ExecutionResult:
    """Result returned by a sandbox execution."""

    stdout: str
    stderr: str
    error: Optional[str] = None

    @property
    def success(self) -> bool:
        return self.error is None


class SandboxBackend(ABC):
    """
    Protocol for sandbox backends.

    Surface: execute + start_session + stop_session + close.
    Session reuse is controlled by the caller-provided session_key passed to
    execute(). start_session/stop_session manage the lifecycle explicitly.
    """

    @abstractmethod
    async def start_session(self, session_key: str) -> None:
        """Start (or reuse) a sandbox session identified by session_key."""
        ...

    @abstractmethod
    async def stop_session(self, session_key: str) -> None:
        """Stop and clean up the sandbox session identified by session_key."""
        ...

    @abstractmethod
    async def execute(
        self,
        code: str,
        session_key: str,
        env: Optional[dict[str, str]] = None,
        timeout: Optional[int] = None,
    ) -> ExecutionResult:
        """Execute code in the sandbox session identified by session_key."""
        ...

    @abstractmethod
    async def close(self) -> None:
        """Release all resources held by this backend."""
        ...


class BaseNoSessionBackend(SandboxBackend):
    """
    Mixin for stateless sandbox backends (e.g. WASM, Vercel).

    Provides no-op start_session and stop_session implementations.
    Subclasses only need to implement execute() and close().
    """

    async def start_session(self, session_key: str) -> None:
        pass

    async def stop_session(self, session_key: str) -> None:
        pass


class SandboxAdapter(ABC):
    """
    Abstract base class for sandbox adapters.

    An adapter bridges a SandboxConfig (DB row) and a SandboxBackend instance.
    It owns credential resolution and backend construction.
    """

    #: Unique key identifying this adapter (matches backend_type in sandbox_providers).
    key: str

    #: Human-readable name for display in the UI.
    display_name: str

    #: Languages this adapter supports (must match Language.name values in DB).
    supported_languages: list[Literal["PYTHON", "TYPESCRIPT"]]

    #: Specs for config keys accepted by this adapter. Subclasses override at class level.
    config_field_specs: list["ConfigFieldSpec"] = []

    @abstractmethod
    def build_backend(self, config: dict[str, Any]) -> SandboxBackend:
        """Construct and return a SandboxBackend from the provided config."""
        ...

    def validate_config(self, config: dict[str, Any]) -> dict[str, Any]:
        """
        Validate config against config_field_specs. Returns the validated config.

        Contract (D9): unknown keys are preserved unchanged.
        Raises ValueError on constraint violations (D3).
        """
        for spec in self.config_field_specs:
            if spec.required and spec.key not in config:
                raise ValueError(f"Missing required config field: {spec.key!r}")
            if spec.key in config and spec.field_type == "select" and spec.choices:
                value = config[spec.key]
                if value not in spec.choices:
                    raise ValueError(
                        f"Invalid value {value!r} for {spec.key!r}; must be one of {spec.choices}"
                    )
        return config
