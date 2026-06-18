from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, JSON, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base

class CampaignRecipient(Base):
    __tablename__ = "campaign_recipients"

    id = Column(Integer, primary_key=True, index=True)
    recipient_id = Column(String, unique=True, index=True, nullable=False)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    investor_id = Column(String, nullable=True)
    investor_name = Column(String, nullable=True)
    investor_type = Column(String, nullable=True)
    contact_name = Column(String, nullable=True)
    contact_email = Column(String, nullable=True)
    contact_phone = Column(String, nullable=True)  # E.164 format: +14155551234
    contact_linkedin_url = Column(String, nullable=True)
    location = Column(String, nullable=True)
    priority = Column(String, nullable=True)
    fit_score = Column(Float, nullable=True)
    fit_reason = Column(String, nullable=True)
    current_status = Column(String, default="not_contacted") # not_contacted, contacted, replied, positive_reply, negative_reply, bounced, unsubscribed
    response_sentiment = Column(String, nullable=True) # positive, negative, neutral
    owner = Column(String, nullable=True)
    tags_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    campaign = relationship("Campaign", back_populates="recipients")
    messages = relationship("CampaignMessage", back_populates="recipient")
    events = relationship("CampaignEvent", back_populates="recipient")
