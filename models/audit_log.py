from sqlalchemy import Column, String, DateTime, Integer, JSON
from sqlalchemy.sql import func
from database import Base

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    actor = Column(String, nullable=False) # user_id or system
    action = Column(String, nullable=False) # created_campaign, approved_message, etc.
    resource_type = Column(String, nullable=False) # campaign, message, recipient
    resource_id = Column(String, nullable=False)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
