from sqlalchemy import Column, DateTime, ForeignKey, String, func

from app.database import Base


class Skill(Base):
    __tablename__ = "skills"

    id = Column(String, primary_key=True, index=True)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=False, index=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)
    department = Column(String, nullable=False)
    status = Column(String, nullable=False, default="draft")
    review_status = Column(String, nullable=False, default="pending")
    created_by = Column(String, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
