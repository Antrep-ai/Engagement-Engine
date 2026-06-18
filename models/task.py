from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Text
from sqlalchemy.sql import func
from database import Base

class DealTask(Base):
    __tablename__ = "deal_tasks"

    id = Column(Integer, primary_key=True, index=True)
    deal_id = Column(String, nullable=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=True)
    recipient_id = Column(Integer, ForeignKey("campaign_recipients.id"), nullable=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=True)
    owner = Column(String, nullable=False)
    due_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String, default="open") # open, in_progress, completed, canceled
    created_at = Column(DateTime(timezone=True), server_default=func.now())
