from sqlalchemy import Column, Integer, String, DateTime, Enum, Boolean
from app.core.db import Base
import datetime

class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    priority = Column(Integer, default=2)
    label = Column(String(50))
    duration_minutes = Column(Integer, default=30)
    time_preference = Column(String(50))
    start_time = Column(DateTime, nullable=True)
    end_time = Column(DateTime, nullable=True)
    status = Column(Enum('pending', 'proposed', 'confirmed'), default='pending')
    is_fixed = Column(Boolean, default=False)