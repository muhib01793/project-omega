"""Safe local file storage backend preventing path traversal and execution."""

from __future__ import annotations

import hashlib
import uuid
from pathlib import Path

from app.core.config import get_settings
from app.core.errors import AppError


class LocalObjectStorage:
    """Stores uploaded files under random UUID keys inside a confined root directory."""

    def __init__(self, root: Path | None = None) -> None:
        self._root = (root or get_settings().resolved_storage_path).resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    @property
    def root(self) -> Path:
        return self._root

    def _safe_resolve(self, storage_key: str) -> Path:
        if not storage_key or ".." in storage_key or "/" in storage_key or "\\" in storage_key:
            raise AppError("Invalid storage key.", code="invalid_storage_key", status_code=400)
        resolved = (self._root / storage_key).resolve()
        try:
            resolved.relative_to(self._root)
        except ValueError as exc:
            raise AppError(
                "Storage path traversal blocked.",
                code="invalid_storage_path",
                status_code=400,
            ) from exc
        return resolved

    def save(self, data: bytes, extension: str) -> tuple[str, str]:
        """Persist bytes safely and return (storage_key, sha256_hex)."""
        clean_ext = "".join(ch for ch in extension.lower() if ch.isalnum() or ch == ".")
        if not clean_ext.startswith("."):
            clean_ext = f".{clean_ext}" if clean_ext else ".bin"
        key = f"{uuid.uuid4().hex}{clean_ext}"
        target = self._safe_resolve(key)
        checksum = hashlib.sha256(data).hexdigest()
        target.write_bytes(data)
        return key, checksum

    def read(self, storage_key: str) -> bytes:
        target = self._safe_resolve(storage_key)
        if not target.exists():
            raise AppError("Stored file not found.", code="file_not_found", status_code=404)
        return target.read_bytes()

    def delete(self, storage_key: str) -> None:
        target = self._safe_resolve(storage_key)
        if target.exists():
            target.unlink()
