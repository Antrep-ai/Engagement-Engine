from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from database import get_db
from schemas.campaign_input_schema import CampaignInputSchema
from schemas.campaign_create_schema import CampaignCreateSchema
from services import campaign_import_service, campaign_creation_service, approval_service, email_sender_service, reminder_service
from services import whatsapp_sender_service
from models import Campaign

router = APIRouter(prefix="/campaigns", tags=["Campaigns"])

@router.post("", status_code=201)
def create_campaign(payload: CampaignCreateSchema, db: Session = Depends(get_db)):
    """
    Creates a new outreach campaign from a Matching Engine shortlist, 
    selecting email and LinkedIn templates, and defining sequence timing.
    """
    result = campaign_creation_service.create_campaign_from_shortlist(db, payload)
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    return result

@router.post("/import")
def import_campaign(payload: CampaignInputSchema, db: Session = Depends(get_db)):
    result = campaign_import_service.import_campaign(db, payload)
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    return result

@router.get("")
def list_campaigns(db: Session = Depends(get_db)):
    campaigns = db.query(Campaign).all()
    return campaigns

@router.get("/{campaign_id}")
def get_campaign(campaign_id: str, db: Session = Depends(get_db)):
    campaign = db.query(Campaign).filter(Campaign.campaign_id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign

@router.post("/{campaign_id}/approve")
def approve_campaign_route(campaign_id: str, actor: str = "admin", db: Session = Depends(get_db)):
    result = approval_service.approve_campaign(db, campaign_id, actor)
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    return result

@router.post("/{campaign_id}/launch")
def launch_campaign(campaign_id: str, payload: dict = Body(default={}), db: Session = Depends(get_db)):
    result = email_sender_service.launch_campaign_simulation(db, campaign_id)
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    return result

@router.post("/{campaign_id}/launch-whatsapp")
def launch_whatsapp(campaign_id: str, db: Session = Depends(get_db)):
    result = whatsapp_sender_service.launch_whatsapp_campaign(db, campaign_id)
    if result["status"] == "error":
        raise HTTPException(status_code=400, detail=result["message"])
    return result

@router.post("/{campaign_id}/run-followup-check")
def run_followup_check(campaign_id: str, db: Session = Depends(get_db)):
    campaign = db.query(Campaign).filter(Campaign.campaign_id == campaign_id).first()
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    
    return reminder_service.run_followup_check(db, campaign.id)
