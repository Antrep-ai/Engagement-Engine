from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Text
from sqlalchemy.sql import func
from database import Base

class Objection(Base):
    __tablename__ = "objections"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    recipient_id = Column(Integer, ForeignKey("campaign_recipients.id"), nullable=False)
    objection_text = Column(Text, nullable=False)
    objection_type = Column(String, nullable=True) # ticket_size, timing, valuation, etc.
    suggested_response = Column(Text, nullable=True)
    status = Column(String, default="pending") # pending, resolved, dismissed
    
    # Direct linkages for compliance / analytics
    investor_id = Column(String, nullable=True, index=True)
    user_id = Column(String, nullable=True, index=True)
    deal_id = Column(String, nullable=True, index=True)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())

