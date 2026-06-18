from pydantic import BaseModel, Field
from typing import Optional

class SystemSettingBase(BaseModel):
    key: str = Field(..., description="Unique setting identifier", examples=["auto_send"])
    value: str = Field(..., description="Stringified value of the setting", examples=["false"])
    description: Optional[str] = Field(None, description="Optional setting description", examples=["Flag to toggle automatic message sending without banker review"])

class SystemSettingCreate(SystemSettingBase):
    pass

class SystemSettingUpdate(BaseModel):
    value: str = Field(..., description="New value for the setting", examples=["true"])
    description: Optional[str] = Field(None, description="Updated description")

class SystemSettingResponse(SystemSettingBase):
    id: int

    class Config:
        from_attributes = True
