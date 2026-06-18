from sqlalchemy.orm import Session
from models import Campaign, CampaignEvent
from connectors.crm_connector import sync_deal_activity

def sync_to_crm(db: Session, campaign_db_id: int, event_type: str, payload: dict):
    """
    Syncs banker campaign activity back to the related CRM deal by querying
    the campaign's deal_id and calling the CRM connector.
    """
    campaign = db.query(Campaign).filter(Campaign.id == campaign_db_id).first()
    deal_id = campaign.deal_id if (campaign and campaign.deal_id) else "unknown"
    
    # Call the external CRM connector
    crm_result = sync_deal_activity(deal_id=deal_id, activity_type=event_type, details=payload)
    
    # Log the event locally in database
    event = CampaignEvent(
        campaign_id=campaign_db_id,
        event_type=event_type,
        event_source="crm_sync_service",
        event_payload_json={
            "activity_data": payload,
            "crm_sync_status": crm_result
        }
    )
    db.add(event)
    db.commit()
    return {"status": "success", "crm_result": crm_result}
