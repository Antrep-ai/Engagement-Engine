from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from services import analytics_service

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/campaigns/{campaign_id}/metrics")
def get_campaign_metrics_route(campaign_id: str, db: Session = Depends(get_db)):
    result = analytics_service.get_campaign_metrics(db, campaign_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result
