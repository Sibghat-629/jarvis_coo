from sqlalchemy import Column, DateTime, ForeignKey, String, func

from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, index=True)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    actor_id = Column(String, ForeignKey("users.id"), nullable=False)
    event_type = Column(String, nullable=False)
    skill_id = Column(String, ForeignKey("skills.id"), nullable=True)
    version_id = Column(String, ForeignKey("skill_versions.id"), nullable=True)
    event_metadata = Column("metadata", String, default="{}")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
