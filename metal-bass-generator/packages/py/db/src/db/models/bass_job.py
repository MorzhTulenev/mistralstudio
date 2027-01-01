from typing import Any

from sqlalchemy import JSON, Column, LargeBinary
from sqlmodel import Field, SQLModel


class BassJob(SQLModel, table=True):
    __tablename__ = "bass_jobs"

    id: str = Field(primary_key=True)
    filename: str = Field(nullable=False)
    content_type: str = Field(nullable=False)
    audio_data: bytes = Field(sa_column=Column(LargeBinary, nullable=False))
    status: str = Field(default="pending", nullable=False, index=True)
    error: str | None = Field(default=None, nullable=True)
    result: dict[str, Any] | None = Field(
        default=None, sa_column=Column(JSON, nullable=True)
    )
