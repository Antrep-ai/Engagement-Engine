from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from services import approval_service
from models import CampaignMessage

router = APIRouter(prefix="/messages", tags=["Messages"])

@router.patch("/{message_id}")
def edit_message_route(message_id: str, payload: dict, db: Session = Depends(get_db)):
    """
    Edit the subject/body of a draft (or rejected) message before approving it.
    Used to manually edit AI-drafted reply responses (message_type="auto_response").
    """
    msg = db.query(CampaignMessage).filter(CampaignMessage.message_id == message_id).first()
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")

    if msg.status not in ("draft", "rejected"):
        raise HTTPException(status_code=400, detail=f"Cannot edit message with status '{msg.status}'")

    if "subject" in payload:
        msg.subject = payload["subject"]
    if "body" in payload:
        msg.body = payload["body"]

    db.commit()
    return {"status": "success", "message_id": message_id, "subject": msg.subject, "body": msg.body}

@router.post("/{message_id}/approve")
def approve_message_route(message_id: str, actor: str = "admin", db: Session = Depends(get_db)):
    result = approval_service.approve_message(db, message_id, actor)
    if result["status"] == "error":
        raise HTTPException(status_code=404, detail=result["message"])
    return result

@router.post("/{message_id}/reject")
def reject_message_route(message_id: str, actor: str = "admin", db: Session = Depends(get_db)):
    result = approval_service.reject_message(db, message_id, actor)
    if result["status"] == "error":
        raise HTTPException(status_code=404, detail=result["message"])
    return result
