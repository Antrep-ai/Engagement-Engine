from groq import Groq
from sqlalchemy.orm import Session
from models import CampaignRecipient, Campaign, CampaignMessage, DealTask
from services.reply_classifier_service import OBJECTION_RESPONSES
from config import settings
import uuid
from datetime import datetime, timezone

# --- Escalation Decision Table ---
# auto_send    : Groq draft → approve → send immediately
# auto_handle  : Pre-written template → send immediately (no Groq needed)
# human_review : Groq draft → hold as draft → create DealTask for human
# hold         : No response needed (OOO, unsubscribed)

AUTO_HANDLE_OBJECTIONS = {"timing", "ticket_size"}
HUMAN_REVIEW_OBJECTIONS = {"valuation", "sector_fit", "competing_investment"}

SYSTEM_PROMPT = (
    "You are an investment outreach assistant for Antrep Invest, an M&A and investment "
    "advisory firm. Draft a short, professional, warm follow-up email reply to an investor "
    "based on their response. Keep it under 120 words. Do not include a subject line or "
    "greeting placeholders like [Name]. Sign off as 'Antrep Invest Team'."
)


def _decide_action(status: str, objection_type: str) -> str:
    if status in ("unsubscribed", "out_of_office"):
        return "hold"
    if status == "positive_reply" and not objection_type:
        return "auto_send"
    if objection_type in AUTO_HANDLE_OBJECTIONS:
        return "auto_handle"
    if objection_type in HUMAN_REVIEW_OBJECTIONS or status in ("negative_reply", "needs_review"):
        return "human_review"
    return "human_review"


def _build_context_prompt(
    rec: CampaignRecipient,
    campaign: Campaign,
    reply_text: str,
    sentiment: str,
    objection_type: str,
    suggested_response: str
) -> str:
    # Count previous sent messages to this investor for context
    prev_msgs = [m for m in (rec.messages or []) if m.status == "sent"]
    prev_count = len(prev_msgs)

    return f"""
Investor: {rec.investor_name or rec.contact_name}
Deal: {campaign.company_name}
Sector: {campaign.sector or 'N/A'} | Sub-sector: {campaign.sub_sector or 'N/A'}
Deal stage: {campaign.deal_stage or 'N/A'} | Transaction type: {campaign.transaction_type or 'N/A'}
Previous messages sent to this investor: {prev_count}

Investor's reply: "{reply_text}"
Detected sentiment: {sentiment}
Detected objection: {objection_type or 'none'}
Suggested talking point: {suggested_response or 'N/A'}

Write the body of a reply email addressing their response.
"""


def _create_call_task(db: Session, rec: CampaignRecipient, campaign: Campaign) -> DealTask:
    """Creates a task to schedule a call after a positive reply — sequence item 3 (orchestration)."""
    task = DealTask(
        deal_id=campaign.deal_id,
        campaign_id=campaign.id,
        recipient_id=rec.id,
        title=f"Schedule call with {rec.investor_name or rec.contact_name}",
        description=(
            f"Investor showed positive interest in {campaign.company_name}. "
            f"Auto-reply was sent. Schedule a follow-up call to move the deal forward."
        ),
        owner=campaign.primary_owner_name or "admin",
        due_at=datetime.now(timezone.utc),
        status="open"
    )
    db.add(task)
    return task


def _create_review_task(
    db: Session,
    rec: CampaignRecipient,
    campaign: Campaign,
    objection_type: str,
    msg_id: str
) -> DealTask:
    """Creates a human-review task for complex objections — escalation routing (item 4)."""
    task = DealTask(
        deal_id=campaign.deal_id,
        campaign_id=campaign.id,
        recipient_id=rec.id,
        title=f"Review reply from {rec.investor_name or rec.contact_name} [{objection_type}]",
        description=(
            f"Investor raised a complex objection: '{objection_type}' on deal {campaign.company_name}.\n"
            f"AI draft saved as message ID: {msg_id}.\n"
            f"Action: Review draft → PATCH /messages/{msg_id} to edit → "
            f"POST /messages/{msg_id}/approve → POST /campaigns/{campaign.campaign_id}/launch"
        ),
        owner=campaign.primary_owner_name or "admin",
        due_at=datetime.now(timezone.utc),
        status="open"
    )
    db.add(task)
    return task


def generate_draft_reply(
    db: Session,
    recipient_db_id: int,
    campaign_db_id: int,
    reply_text: str,
    objection_type: str = None,
    sentiment: str = "neutral",
    suggested_response: str = None
) -> dict:
    """
    Agentic reply handler. Decides action, generates response, and executes:

    auto_send    → positive reply, no objection  → Groq draft → send immediately + call task
    auto_handle  → timing / ticket_size          → pre-written template → send immediately
    human_review → valuation / sector / complex  → Groq draft → hold + DealTask for human
    hold         → unsubscribed / OOO            → do nothing

    Returns dict: { action, draft_message_id, send_result, task }
    """
    rec = db.query(CampaignRecipient).filter(CampaignRecipient.id == recipient_db_id).first()
    campaign = db.query(Campaign).filter(Campaign.id == campaign_db_id).first()

    if not rec or not campaign:
        return {"action": "error", "reason": "recipient or campaign not found"}

    action = _decide_action(sentiment, objection_type)

    # ── HOLD: OOO or unsubscribed — no reply needed ─────────────────────────
    if action == "hold":
        return {"action": "hold", "reason": f"no reply needed for status={sentiment}"}

    # ── AUTO_HANDLE: simple objection, use pre-written template ─────────────
    if action == "auto_handle":
        body = OBJECTION_RESPONSES.get(
            objection_type,
            "Thank you for your response. We will keep you updated and reach out when the timing is right."
        )
        msg = CampaignMessage(
            message_id=f"MSG-AUTO-{uuid.uuid4().hex[:8]}",
            campaign_id=campaign_db_id,
            recipient_id=recipient_db_id,
            channel="email",
            message_type="auto_response",
            subject=f"Re: {campaign.company_name}",
            body=body,
            status="approved",
            requires_approval=False
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)

        from services.email_sender_service import send_reply_message
        send_result = send_reply_message(db, msg)

        return {
            "action": "auto_handle",
            "draft_message_id": msg.message_id,
            "send_result": send_result
        }

    # ── GROQ DRAFT required for auto_send and human_review ──────────────────
    groq_key = settings.GROQ_API_KEY or ""
    if not groq_key or groq_key == "paste_your_groq_api_key_here":
        return {"action": "skipped", "reason": "GROQ_API_KEY not configured"}

    client = Groq(api_key=groq_key)
    user_prompt = _build_context_prompt(
        rec, campaign, reply_text, sentiment, objection_type, suggested_response
    )
    completion = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt}
        ],
        temperature=0.4,
    )
    draft_body = completion.choices[0].message.content.strip()

    # ── AUTO_SEND: positive reply, no objection → send immediately ───────────
    if action == "auto_send":
        msg = CampaignMessage(
            message_id=f"MSG-AUTO-{uuid.uuid4().hex[:8]}",
            campaign_id=campaign_db_id,
            recipient_id=recipient_db_id,
            channel="email",
            message_type="auto_response",
            subject=f"Re: {campaign.company_name}",
            body=draft_body,
            status="approved",
            requires_approval=False
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)

        from services.email_sender_service import send_reply_message
        send_result = send_reply_message(db, msg)

        # Orchestration: positive reply → stop follow-up sequence (status already
        # updated to "positive_reply" by classifier, so reminder_service skips them)
        # + create a call task so the banker knows to follow up personally
        task = _create_call_task(db, rec, campaign)
        db.commit()

        return {
            "action": "auto_send",
            "draft_message_id": msg.message_id,
            "send_result": send_result,
            "task": f"Call task created for {rec.investor_name or rec.contact_name}"
        }

    # ── HUMAN_REVIEW: complex objection → draft + task for banker ───────────
    msg = CampaignMessage(
        message_id=f"MSG-AUTO-{uuid.uuid4().hex[:8]}",
        campaign_id=campaign_db_id,
        recipient_id=recipient_db_id,
        channel="email",
        message_type="auto_response",
        subject=f"Re: {campaign.company_name}",
        body=draft_body,
        status="draft",
        requires_approval=True
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    task = _create_review_task(db, rec, campaign, objection_type or "complex_reply", msg.message_id)
    db.commit()

    return {
        "action": "human_review",
        "draft_message_id": msg.message_id,
        "task": f"Review task created: {task.title}"
    }
