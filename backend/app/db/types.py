"""Portable column types (pgvector on PostgreSQL when available, JSON otherwise)."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import JSON, Text
from sqlalchemy.engine import Dialect
from sqlalchemy.types import TypeDecorator

try:
    from pgvector.sqlalchemy import Vector as _PgVector

    HAS_PGVECTOR = True
except ImportError:  # pragma: no cover - pgvector optional for SQLite tests
    _PgVector = None
    HAS_PGVECTOR = False


class PortableEmbedding(TypeDecorator[list[float]]):
    """Stores float vectors as pgvector `vector(dim)` on PostgreSQL or JSON text on SQLite."""

    impl = Text
    cache_ok = True

    def __init__(self, dimension: int = 384) -> None:
        super().__init__()
        self.dimension = dimension

    def load_dialect_impl(self, dialect: Dialect) -> Any:
        if dialect.name == "postgresql" and HAS_PGVECTOR and _PgVector is not None:
            return dialect.type_descriptor(_PgVector(self.dimension))
        return dialect.type_descriptor(JSON())

    def process_bind_param(self, value: list[float] | None, dialect: Dialect) -> Any:
        if value is None:
            return None
        return [float(x) for x in value]

    def process_result_value(self, value: Any, dialect: Dialect) -> list[float] | None:
        if value is None:
            return None
        if isinstance(value, str):
            parsed = json.loads(value)
            return [float(x) for x in parsed]
        return [float(x) for x in value]
