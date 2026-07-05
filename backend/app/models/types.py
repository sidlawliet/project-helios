"""SQLAlchemy type helpers — PostgreSQL types with SQLite fallback."""
import uuid
from sqlalchemy import TypeDecorator, String, Text, LargeBinary


class GUID(TypeDecorator):
    """Platform-independent GUID type. Uses PostgreSQL UUID natively, falls back to CHAR(36) on SQLite.
    Stores hyphenated form (str(uuid)) so SQL string comparisons match Python's default UUID repr."""
    impl = String(36)
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import UUID
            return dialect.type_descriptor(UUID(as_uuid=True))
        return dialect.type_descriptor(String(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if dialect.name == "postgresql":
            return value
        if isinstance(value, uuid.UUID):
            return str(value)
        return str(uuid.UUID(value))

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        if dialect.name == "postgresql":
            return value
        if isinstance(value, uuid.UUID):
            return value
        return uuid.UUID(value)

    def coerce_compared_value(self, op, value):
        """Ensure comparisons against the column use UUID coercion (via this TypeDecorator's process_bind_param)."""
        return self


class JSON(TypeDecorator):
    """Platform-independent JSON type. Uses PostgreSQL JSONB natively, TEXT on SQLite."""
    impl = Text
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            from sqlalchemy.dialects.postgresql import JSON
            return dialect.type_descriptor(JSON())
        return dialect.type_descriptor(Text())

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        import json
        if dialect.name == "postgresql":
            return value
        return json.dumps(value)

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        import json
        if dialect.name == "postgresql":
            return value
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value
