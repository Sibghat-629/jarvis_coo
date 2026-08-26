import json
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


_ALLOWED_TOOLS = {"calendar", "email", "crm", "database", "documents"}


class SkillCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1, max_length=2000)
    department: str = Field(..., min_length=1, max_length=100)
    instructions: str = Field(..., min_length=1, max_length=20000)
    requested_tools: List[str] = Field(default_factory=list)

    @field_validator("requested_tools")
    @classmethod
    def validate_tools(cls, value):
        invalid = [tool for tool in value if tool not in _ALLOWED_TOOLS]
        if invalid:
            raise ValueError(f"requested tool '{invalid[0]}' is not allowed")
        return value


class SkillUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, min_length=1, max_length=2000)
    department: Optional[str] = Field(default=None, min_length=1, max_length=100)
    instructions: Optional[str] = Field(default=None, min_length=1, max_length=20000)
    requested_tools: Optional[List[str]] = None

    @field_validator("requested_tools")
    @classmethod
    def validate_tools(cls, value):
        if value is None:
            return value
        invalid = [tool for tool in value if tool not in _ALLOWED_TOOLS]
        if invalid:
            raise ValueError(f"requested tool '{invalid[0]}' is not allowed")
        return value


class SkillRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    name: str
    description: str
    department: str
    status: str
    review_status: str
    created_by: str
    created_at: datetime
    updated_at: datetime
    versions: List["SkillVersionRead"] = []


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
