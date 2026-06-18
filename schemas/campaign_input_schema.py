from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional

class CampaignInfo(BaseModel):
    id: str
    deal_id: Optional[str] = None
    company_name: str
    sector: Optional[str] = None
    sub_sector: Optional[str] = None
    campaign_type: Optional[str] = None
    transaction_type: Optional[str] = None
    deal_stage: Optional[str] = None
    primary_owner_name: Optional[str] = None
    review_owner_name: Optional[str] = None
    sender_name: Optional[str] = None
    sender_email: Optional[str] = None

class RecipientInfo(BaseModel):
    id: str
    investor_id: Optional[str] = None
    investor_name: Optional[str] = None
    investor_type: Optional[str] = None
    contact_name: Optional[str] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None  # E.164 format: +14155551234
    contact_linkedin_url: Optional[str] = None
    location: Optional[str] = None
    priority: Optional[str] = None
    fit_score: Optional[float] = None
    fit_reason: Optional[str] = None
    owner: Optional[str] = None
    tags: Optional[List[str]] = None

class MessageInfo(BaseModel):
    id: str
    recipient_id: str
    channel: str = "email"
    message_type: str
    subject: Optional[str] = None
    body: str

class SequenceStep(BaseModel):
    id: str
    step_number: int
    day_offset: int
    channel: str
    action_type: str
    template_type: Optional[str] = None
    email_subject_template: Optional[str] = None
    email_body_template: Optional[str] = None
    linkedin_body_template: Optional[str] = None
    whatsapp_body_template: Optional[str] = None
    condition: Optional[str] = None
    owner_type: Optional[str] = None
    requires_manual_approval: bool = True

class CampaignInputSchema(BaseModel):
    schema_version: str
    source_system: str
    campaign: CampaignInfo
    recipients: List[RecipientInfo]
    outreach_messages: List[MessageInfo]
    follow_up_sequence: List[SequenceStep]
    message_variants: Optional[List[Dict[str, Any]]] = None
    assets: Optional[List[Dict[str, Any]]] = None
    reply_handling_context: Optional[Dict[str, Any]] = None
    crm_mapping: Optional[Dict[str, Any]] = None
    analytics_config: Optional[Dict[str, Any]] = None
