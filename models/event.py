from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, JSON
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base

class CampaignEvent(Base):
    __tablename__ = "campaign_events"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    recipient_id = Column(Integer, ForeignKey("campaign_recipients.id"), nullable=True)
    message_id = Column(Integer, ForeignKey("campaign_messages.id"), nullable=True)
    event_type = Column(String, nullable=False) # email_sent, email_opened, link_clicked, reply_received, crm_stage_updated
    event_source = Column(String, nullable=False) # simulation, sendgrid, crm, etc.
    event_payload_json = Column(JSON, nullable=True)
    occurred_at = Column(DateTime(timezone=True), server_default=func.now())

    campaign = relationship("Campaign", back_populates="events")
    recipient = relationship("CampaignRecipient", back_populates="events")
    message = relationship("CampaignMessage", back_populates="events")

class ProviderWebhookEvent(Base):
    __tablename__ = "provider_webhook_events"

    id = Column(Integer, primary_key=True, index=True)
    provider = Column(String, nullable=False)
    raw_payload_json = Column(JSON, nullable=False)
    processed = Column(String, default="pending") # pending, success, failed
    created_at = Column(DateTime(timezone=True), server_default=func.now())

class SuppressionList(Base):
    __tablename__ = "suppression_list"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    reason = Column(String, nullable=False) # bounce, unsubscribe, manual
    source = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
