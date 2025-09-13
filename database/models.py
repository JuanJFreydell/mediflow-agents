from sqlalchemy import Column, String, DateTime, Text, ForeignKey, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()

class Patient(Base):
    __tablename__ = "patients"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(255), nullable=False)
    date_of_birth = Column(DateTime)
    gender = Column(String(10))
    contact_info = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    reports = relationship("MedicalReport", back_populates="patient")
    agent_sessions = relationship("AgentSession", back_populates="patient")

class MedicalReport(Base):
    __tablename__ = "medical_reports"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id = Column(String, ForeignKey("patients.id"), nullable=False)
    report_type = Column(String(100), nullable=False)  # e.g., "blood_test", "xray", "mri", "cardiac_markers", "coagulation_studies", "metabolic_markers", "blood_cultures", "respiratory_pcr_panel"
    report_data = Column(JSON, nullable=False)  # Raw report data
    analysis_results = Column(JSON)  # AI analysis results
    status = Column(String(50), default="pending")  # pending, processing, completed, failed
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    patient = relationship("Patient", back_populates="reports")

class AgentSession(Base):
    __tablename__ = "agent_sessions"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    patient_id = Column(String, ForeignKey("patients.id"), nullable=False)
    session_type = Column(String(50), default="patient_analysis")
    status = Column(String(50), default="active")  # active, completed, terminated
    created_at = Column(DateTime, default=datetime.utcnow)
    terminated_at = Column(DateTime)
    session_metadata = Column(JSON)  # Additional session information
    
    # Relationships
    patient = relationship("Patient", back_populates="agent_sessions")
    notifications = relationship("Notification", back_populates="agent_session")

class Notification(Base):
    __tablename__ = "notifications"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    agent_session_id = Column(String, ForeignKey("agent_sessions.id"), nullable=False)
    notification_type = Column(String(50), nullable=False)  # e.g., "analysis_complete", "error", "warning"
    message = Column(Text, nullable=False)
    data = Column(JSON)  # Additional notification data
    status = Column(String(50), default="pending")  # pending, sent, failed
    created_at = Column(DateTime, default=datetime.utcnow)
    sent_at = Column(DateTime)
    
    # Relationships
    agent_session = relationship("AgentSession", back_populates="notifications")
