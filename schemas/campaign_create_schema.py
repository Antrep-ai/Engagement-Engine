from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class CampaignCreateInfo(BaseModel):
    id: str = Field(..., description="Unique campaign ID", examples=["camp_001"])
    deal_id: Optional[str] = Field(None, description="Related CRM deal ID", examples=["deal_101"])
    company_name: str = Field(..., description="Name of the company/startup raising capital", examples=["Orion Biotech"])
    sector: Optional[str] = Field(None, description="Primary sector", examples=["Healthcare"])
    sub_sector: Optional[str] = Field(None, description="Sub-sector", examples=["Therapeutics"])
    campaign_type: Optional[str] = Field(None, description="Type of campaign", examples=["Teaser Outreach"])
    transaction_type: Optional[str] = Field(None, description="Transaction type", examples=["Series A"])
    deal_stage: Optional[str] = Field(None, description="Deal stage", examples=["Phase 1"])
    primary_owner_name: Optional[str] = Field(None, description="Lead Banker Name", examples=["Alice Banker"])
    review_owner_name: Optional[str] = Field(None, description="Reviewing Banker Name", examples=["Bob Senior"])
    sender_name: Optional[str] = Field(None, description="Sender Name", examples=["Orion Biotech IR"])
    sender_email: Optional[str] = Field(None, description="Sender Email", examples=["ir@orionbiotech.com"])

class ShortlistRecipient(BaseModel):
    id: str = Field(..., description="Recipient ID unique to campaign", examples=["rec_001"])
    investor_id: str = Field(..., description="Investor profile ID", examples=["inv_442"])
    investor_name: str = Field(..., description="Investor organization name", examples=["Blue Horizon Ventures"])
    investor_type: str = Field(..., description="Investor type", examples=["VC"])
    contact_name: str = Field(..., description="Contact person name", examples=["Jane Smith"])
    contact_email: str = Field(..., description="Contact email", examples=["jane.smith@bluehorizon.com"])
    contact_phone: Optional[str] = Field(None, description="Contact phone", examples=["+14155552671"])
    contact_linkedin_url: Optional[str] = Field(None, description="Contact LinkedIn URL", examples=["https://linkedin.com/in/janesmith"])
    location: Optional[str] = Field(None, description="City/Location", examples=["San Francisco"])
    priority: Optional[str] = Field(None, description="Outreach priority tier", examples=["High"])
    fit_score: Optional[float] = Field(None, description="Calculated matching fit score", examples=[0.92])
    fit_reason: Optional[str] = Field(None, description="Justification for match", examples=["Active investor in therapeutics with $10M dry powder."])
    owner: Optional[str] = Field(None, description="Owner of the relationship", examples=["Alice Banker"])

class TemplateSelection(BaseModel):
    email_subject_template: Optional[str] = Field(None, description="Subject template with jinja variables", examples=["Investment Opportunity: {{ company_name }}"])
    email_body_template: Optional[str] = Field(None, description="Body template with jinja variables", examples=["Hi {{ contact_name }},\n\nWe are pleased to introduce {{ company_name }} which is raising a {{ transaction_type }} round..."])
    linkedin_body_template: Optional[str] = Field(None, description="LinkedIn connection note template", examples=["Hi {{ contact_name }}, noticed your interest in {{ sector }}. Let's connect regarding {{ company_name }}."])

class SequenceStepCreateInfo(BaseModel):
    step_number: int = Field(..., description="Sequence step order", examples=[1])
    day_offset: int = Field(..., description="Days after prior step to trigger", examples=[3])
    channel: str = Field(..., description="Channel: email, linkedin, or whatsapp", examples=["email"])
    action_type: str = Field(..., description="Action: send_message or task", examples=["send_message"])
    template_type: Optional[str] = Field(None, description="Type reference", examples=["follow_up_1"])
    email_subject_template: Optional[str] = Field(None, description="Step specific subject template")
    email_body_template: Optional[str] = Field(None, description="Step specific body template")
    linkedin_body_template: Optional[str] = Field(None, description="Step specific linkedin template")
    whatsapp_body_template: Optional[str] = Field(None, description="Step specific whatsapp template")
    requires_manual_approval: bool = Field(True, description="Whether human review is required before execution")

class CampaignCreateSchema(BaseModel):
    schema_version: str = Field("1.0", description="Schema version of this payload")
    source_system: str = Field("Matching Engine", description="Upstream source system")
    campaign: CampaignCreateInfo
    shortlist_recipients: List[ShortlistRecipient]
    templates: TemplateSelection
    sequence_steps: List[SequenceStepCreateInfo]
