from sqlalchemy import Column, String, DateTime, ForeignKey, Integer, Boolean
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base

class CampaignSequenceStep(Base):
    __tablename__ = "campaign_sequence_steps"

    id = Column(Integer, primary_key=True, index=True)
    sequence_id = Column(String, nullable=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)
    step_number = Column(Integer, nullable=False)
    day_offset = Column(Integer, nullable=False)
    channel = Column(String, nullable=False) # email, linkedin
    action_type = Column(String, nullable=False) # send_message, task
    template_type = Column(String, nullable=True) # follow_up_1, follow_up_2
    email_subject_template = Column(String, nullable=True)
    email_body_template = Column(String, nullable=True)
    linkedin_body_template = Column(String, nullable=True)
    whatsapp_body_template = Column(String, nullable=True)
    condition = Column(String, nullable=True) # no_reply
    owner_type = Column(String, nullable=True)
    requires_manual_approval = Column(Boolean, default=True)

    campaign = relationship("Campaign", back_populates="sequence_steps")
