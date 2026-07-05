import uuid
from sqlalchemy import String, Text, Integer, BigInteger, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models import Base
from app.models.types import GUID, JSON


class FileNode(Base):
    __tablename__ = "file_nodes"

    id: Mapped[uuid.UUID] = mapped_column(GUID, primary_key=True, default=uuid.uuid4)
    repository_id: Mapped[uuid.UUID] = mapped_column(GUID, ForeignKey("repositories.id", ondelete="CASCADE"))
    path: Mapped[str] = mapped_column(Text, nullable=False)
    directory: Mapped[str] = mapped_column(Text, nullable=False)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    extension: Mapped[str | None] = mapped_column(String(20), nullable=True)
    language: Mapped[str | None] = mapped_column(String(50), nullable=True)
    size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    loc: Mapped[int] = mapped_column(Integer, default=0)
    complexity: Mapped[float | None] = mapped_column(Float, nullable=True)
    maintainability: Mapped[float | None] = mapped_column(Float, nullable=True)
    tech_debt_est: Mapped[float | None] = mapped_column(Float, nullable=True)
    dependencies: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    ai_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    content_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)

    repository = relationship("Repository", back_populates="file_nodes")

    __table_args__ = (
        {"extend_existing": True}
    )
