from pydantic import BaseModel, ConfigDict, Field


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    organization_id: str
    name: str
    role: str


class UserCreate(BaseModel):
    id: str = Field(..., min_length=1, max_length=120)
    organization_id: str = Field(..., min_length=1, max_length=120)
    name: str = Field(..., min_length=1, max_length=200)
    role: str = Field(..., pattern=r"^(owner|member)$")
