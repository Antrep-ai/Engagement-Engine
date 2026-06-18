from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from database import get_db
from services import reply_classifier_service
from services.reply_classifier_service import OBJECTION_RESPONSES
from models import CampaignRecipient, Objection, Campaign
from schemas.objection_schema import ObjectionCreate, ObjectionResponse, ObjectionSuggest
from typing import List, Optional

router = APIRouter(prefix="/campaigns", tags=["Objections"])

@router.post("/{campaign_id}/recipients/{recipient_id}/reply")
def log_manual_reply(campaign_id: str, recipient_id: str, payload: dict, db: Session = Depends(get_db)):
    """
    Logs an investor reply manually and auto-classifies objection types and sentiment.
    """
    rec = db.query(CampaignRecipient).filter(
        CampaignRecipient.recipient_id == recipient_id,
        CampaignRecipient.campaign.has(campaign_id=campaign_id)
    ).first()

    if not rec:
        raise HTTPException(status_code=404, detail="Recipient not found")
    
    reply_text = payload.get("reply_text", "")
    
    status, obj_type = reply_classifier_service.classify_reply(db, rec.id, rec.campaign_id, reply_text)
    
    return {
        "status": status,
        "objection_type": obj_type
    }

@router.post("/objections", response_model=ObjectionResponse)
def log_manual_objection(payload: ObjectionCreate, db: Session = Depends(get_db)):
    """
    Manually logs a structured objection from an investor contact. 
    Enforces compliance linkages to investor_id, user_id, and deal_id automatically.
    """
    # Find recipient and campaign
    rec = db.query(CampaignRecipient).filter(
        CampaignRecipient.recipient_id == payload.recipient_id,
        CampaignRecipient.campaign.has(campaign_id=payload.campaign_id)
    ).first()
    
    if not rec:
        raise HTTPException(status_code=404, detail="Recipient not found")
        
    campaign = rec.campaign
    
    # Resolve mapping variables
    investor_id = rec.investor_id
    user_id = payload.user_id or rec.owner or campaign.primary_owner_name
    deal_id = campaign.deal_id
    
    suggested = OBJECTION_RESPONSES.get(payload.objection_type, "Thank you for your response. We will keep you updated.")
    
    db_obj = Objection(
        campaign_id=campaign.id,
        recipient_id=rec.id,
        objection_text=payload.objection_text,
        objection_type=payload.objection_type,
        suggested_response=suggested,
        status="pending",
        investor_id=investor_id,
        user_id=user_id,
        deal_id=deal_id
    )
    
    db.add(db_obj)
    db.commit()
    db.refresh(db_obj)
    
    # Sync activity to CRM
    from services.crm_sync_service import sync_to_crm
    sync_to_crm(
        db=db,
        campaign_db_id=campaign.id,
        event_type="objection_logged",
        payload={
            "recipient_id": rec.recipient_id,
            "investor_name": rec.investor_name,
            "objection_type": payload.objection_type,
            "objection_text": payload.objection_text,
            "suggested_response": suggested,
            "deal_id": deal_id
        }
    )
    
    return db_obj

@router.get("/objections", response_model=List[ObjectionResponse])
def list_objections(
    investor_id: Optional[str] = Query(None, description="Filter objections by investor ID"),
    user_id: Optional[str] = Query(None, description="Filter objections by banker/user ID"),
    deal_id: Optional[str] = Query(None, description="Filter objections by CRM deal ID"),
    campaign_id: Optional[str] = Query(None, description="Filter objections by Campaign ID"),
    db: Session = Depends(get_db)
):
    """
    Retrieve objections logged across campaign outreach, filtered by investor, user/banker, or CRM deal.
    """
    query = db.query(Objection)
    
    if investor_id:
        query = query.filter(Objection.investor_id == investor_id)
    if user_id:
        query = query.filter(Objection.user_id == user_id)
    if deal_id:
        query = query.filter(Objection.deal_id == deal_id)
    if campaign_id:
        # Resolve DB campaign id from campaign_id string
        camp = db.query(Campaign).filter(Campaign.campaign_id == campaign_id).first()
        if camp:
            query = query.filter(Objection.campaign_id == camp.id)
            
    return query.all()

@router.get("/objections/suggest", response_model=ObjectionSuggest)
def suggest_objection_response(objection_type: str = Query(..., description="The type of objection (e.g. ticket_size, valuation, timing)")):
    """
    Fetch the suggested outreach template response mapping for a given objection type.
    """
    if objection_type not in OBJECTION_RESPONSES:
        raise HTTPException(status_code=404, detail=f"No suggested response mapped for objection type '{objection_type}'.")
    
    return ObjectionSuggest(
        objection_type=objection_type,
        suggested_response=OBJECTION_RESPONSES[objection_type]
    )

