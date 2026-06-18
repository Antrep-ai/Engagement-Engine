from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from database import get_db
from models import SystemSetting
from schemas.setting_schema import SystemSettingCreate, SystemSettingUpdate, SystemSettingResponse
from typing import List

router = APIRouter(prefix="/settings", tags=["Settings"])

@router.get("", response_model=List[SystemSettingResponse])
def get_all_settings(db: Session = Depends(get_db)):
    """
    Retrieve all system-wide admin settings.
    """
    return db.query(SystemSetting).all()

@router.get("/{key}", response_model=SystemSettingResponse)
def get_setting_by_key(key: str, db: Session = Depends(get_db)):
    """
    Get a specific configuration setting by its key.
    """
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not setting:
        raise HTTPException(status_code=404, detail=f"Setting '{key}' not found.")
    return setting

@router.post("", response_model=SystemSettingResponse)
def create_or_update_setting(payload: SystemSettingCreate, db: Session = Depends(get_db)):
    """
    Create or update a system setting. 
    Common settings:
    - **key**: "auto_send" (value: "true" or "false")
    """
    setting = db.query(SystemSetting).filter(SystemSetting.key == payload.key).first()
    if setting:
        setting.value = payload.value
        if payload.description:
            setting.description = payload.description
    else:
        setting = SystemSetting(
            key=payload.key,
            value=payload.value,
            description=payload.description
        )
        db.add(setting)
    
    db.commit()
    db.refresh(setting)
    return setting

@router.patch("/{key}", response_model=SystemSettingResponse)
def patch_setting(key: str, payload: SystemSettingUpdate, db: Session = Depends(get_db)):
    """
    Update a setting value or description by key.
    """
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not setting:
        raise HTTPException(status_code=404, detail=f"Setting '{key}' not found.")
    
    setting.value = payload.value
    if payload.description is not None:
        setting.description = payload.description
        
    db.commit()
    db.refresh(setting)
    return setting
