from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


# Import all models so they register with Base.metadata for Alembic
from app.models.repository import Repository  # noqa: F401, E402
from app.models.analysis import Analysis, AgentRun, Finding  # noqa: F401, E402
from app.models.file import FileNode  # noqa: F401, E402
