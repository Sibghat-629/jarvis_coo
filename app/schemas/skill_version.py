import json
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

_ALLOWED_TOOLS = {"calendar", "email", "crm", "database", "documents"}


class SkillVersionCreate(BaseModel):
    instructions: str = Field(..., min_length=1, max_length=20000)
    requested_tools: List[str] = Field(default_factory=list)

    @field_validator("requested_tools")
    @classmethod
    def validate_tools(cls, value):
        invalid = [tool for tool in value if tool not in _ALLOWED_TOOLS]
        if invalid:
            raise ValueError(f"requested tool '{invalid[0]}' is not allowed")
        return value


class SkillVersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    skill_id: str
    organization_id: str
    version_number: int
    instructions: str
    requested_tools: List[str]
    status: str
    created_by: str
    created_at: datetime
    activated_at: Optional[str] = None
    is_active: bool
    content_hash: str

    @field_validator("requested_tools", mode="before")
    @classmethod
    def parse_requested_tools(cls, value):
        return json.loads(value) if isinstance(value, str) else value


class SkillVersionActivationResult(BaseModel):
    skill_id: str
    version_id: str
    status: str
    organization_id: str
