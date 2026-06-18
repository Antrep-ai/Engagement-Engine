from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, JSON, Boolean, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base

class CampaignMessage(Base):
    __tablename__ = "campaign_messages"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(String, unique=True, index=True, nullable=False)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    recipient_id = Column(Integer, ForeignKey("campaign_recipients.id"), nullable=False)
    channel = Column(String, default="email") # email, linkedin
    message_type = Column(String, nullable=False) # initial_outreach, follow_up_1, etc.
    subject = Column(String, nullable=True)
    body = Column(Text, nullable=False)
    status = Column(String, default="draft") # draft, pending_approval, approved, rejected, sent, failed
    requires_approval = Column(Boolean, default=True)
    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime(timezone=True), nullable=True)
    provider = Column(String, nullable=True)
    provider_message_id = Column(String, nullable=True, index=True)
    
    sent_at = Column(DateTime(timezone=True), nullable=True)
    opened_at = Column(DateTime(timezone=True), nullable=True)
    clicked_at = Column(DateTime(timezone=True), nullable=True)
    replied_at = Column(DateTime(timezone=True), nullable=True)
    bounced_at = Column(DateTime(timezone=True), nullable=True)
    response_sentiment = Column(String, nullable=True) # positive, negative, neutral
    
    tracking_json = Column(JSON, nullable=True)
    attachments_json = Column(JSON, nullable=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


    campaign = relationship("Campaign", back_populates="messages")
    recipient = relationship("CampaignRecipient", back_populates="messages")
    events = relationship("CampaignEvent", back_populates="message")
