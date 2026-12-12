"""Safety policy, path containment, and digest-bound ActionIntent."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


class PolicyViolation(PermissionError):
    """Raised when an operation violates read-only or path containment policy."""


@dataclass(frozen=True)
class ActionIntent:
    action: str
    target_path: str
    payload_digest: str
    dry_run: bool = True

    @classmethod
    def create(cls, action: str, target_path: Path | str, payload: Any, dry_run: bool = True) -> "ActionIntent":
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return cls(
            action=action,
            target_path=str(target_path),
            payload_digest=digest,
            dry_run=dry_run,
        )

    def verify_payload(self, payload: Any) -> bool:
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        expected = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        return expected == self.payload_digest


class WorkspacePolicy:
    """Enforces read-only defaults and strict workspace path containment."""

    def __init__(self, workspace_root: Path | None = None, allow_writes: bool = False) -> None:
        self.workspace_root = (workspace_root or Path.cwd()).resolve()
        self.allow_writes = allow_writes

    def contain_path(self, candidate: Path | str) -> Path:
        raw = Path(candidate)
        resolved = raw.resolve() if raw.is_absolute() else (self.workspace_root / raw).resolve()
        if not resolved.is_relative_to(self.workspace_root):
            raise PolicyViolation(
                f"Path '{resolved}' escapes workspace root '{self.workspace_root}'. "
                "Keep your pushpins on the corkboard."
            )
        return resolved

    def authorize_write(self, intent: ActionIntent, payload: Any) -> Path:
        if intent.dry_run or not self.allow_writes:
            raise PolicyViolation(
                f"Write blocked for action '{intent.action}' (dry_run={intent.dry_run}, "
                f"allow_writes={self.allow_writes})."
            )
        if not intent.verify_payload(payload):
            raise PolicyViolation(
                f"Digest mismatch for ActionIntent '{intent.action}': payload was altered after signing."
            )
        return self.contain_path(intent.target_path)
