from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, JSON, Boolean, Text
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base

class Campaign(Base):
    __tablename__ = "campaigns"
    
    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(String, unique=True, index=True, nullable=False)
    deal_id = Column(String, nullable=True)
    company_name = Column(String, nullable=False)
    sector = Column(String, nullable=True)
    sub_sector = Column(String, nullable=True)
    campaign_type = Column(String, nullable=True)
    transaction_type = Column(String, nullable=True)
    deal_stage = Column(String, nullable=True)
    status = Column(String, default="draft") # draft, approved, running, completed, paused
    primary_owner_name = Column(String, nullable=True)
    review_owner_name = Column(String, nullable=True)
    sender_name = Column(String, nullable=True)
    sender_email = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    recipients = relationship("CampaignRecipient", back_populates="campaign")
    messages = relationship("CampaignMessage", back_populates="campaign")
    sequence_steps = relationship("CampaignSequenceStep", back_populates="campaign")
    events = relationship("CampaignEvent", back_populates="campaign")
