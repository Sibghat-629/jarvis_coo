from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    actor_id: str
    event_type: str
    skill_id: str | None
    version_id: str | None
    metadata: str = Field(validation_alias="event_metadata")
    created_at: datetime
