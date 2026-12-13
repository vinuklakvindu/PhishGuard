from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.utils.time import utcnow


class Scan(db.Model):
    __tablename__ = "scans"
    __table_args__ = (Index("ix_scans_user_id_created_at", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    url: Mapped[str] = mapped_column(Text)
    normalised_url: Mapped[str] = mapped_column(Text)
    risk_level: Mapped[str] = mapped_column(String(10))
    probability: Mapped[float]
    model_version_id: Mapped[int] = mapped_column(ForeignKey("model_versions.id"))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    user = relationship("User", back_populates="scans")
    model_version = relationship("ModelVersion")
    details = relationship(
        "ScanFeature", back_populates="scan", uselist=False, cascade="all, delete-orphan"
    )
    feedback = relationship("Feedback", back_populates="scan", cascade="all, delete-orphan")


class ScanFeature(db.Model):
    __tablename__ = "scan_features"

    scan_id: Mapped[int] = mapped_column(
        ForeignKey("scans.id", ondelete="CASCADE"), primary_key=True
    )
    features: Mapped[dict[str, Any]] = mapped_column(JSON)
    warning_signs: Mapped[list[dict[str, Any]]] = mapped_column(JSON)

    scan = relationship("Scan", back_populates="details")


class Feedback(db.Model):
    __tablename__ = "feedback"
    __table_args__ = (UniqueConstraint("scan_id", "user_id", name="uq_feedback_scan_user"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    scan_id: Mapped[int] = mapped_column(ForeignKey("scans.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    is_correct: Mapped[bool]
    comment: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(default=utcnow)

    scan = relationship("Scan", back_populates="feedback")
    user = relationship("User", back_populates="feedback")
