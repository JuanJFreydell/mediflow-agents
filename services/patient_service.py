import logging
from typing import Dict, List, Optional, Any
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc

from database import get_session, Patient, MedicalReport, AgentSession, Notification
from agents import MedicalAgentPlanner

logger = logging.getLogger(__name__)

class PatientService:
    """
    Service for handling patient data operations and integration with the planner.
    This service acts as the bridge between the database and the AI agent system.
    """
    
    def __init__(self, planner: MedicalAgentPlanner):
        self.planner = planner
    
    async def create_patient(self, patient_data: Dict[str, Any]) -> str:
        """Create a new patient in the database"""
        try:
            # Convert date_of_birth string to datetime if provided
            date_of_birth = patient_data.get("date_of_birth")
            if date_of_birth and isinstance(date_of_birth, str):
                try:
                    date_of_birth = datetime.fromisoformat(date_of_birth).date()
                except ValueError:
                    logger.warning(f"Invalid date format for date_of_birth: {date_of_birth}")
                    date_of_birth = None
            
            with get_session() as db:
                patient = Patient(
                    name=patient_data["name"],
                    date_of_birth=date_of_birth,
                    gender=patient_data.get("gender"),
                    contact_info=patient_data.get("contact_info", {})
                )
                db.add(patient)
                db.commit()
                db.refresh(patient)
                
                logger.info(f"Created patient {patient.id} with name {patient.name}")
                return {
                    "success": True,
                    "patient_id": patient.id,
                    "message": "Patient created successfully"
                }
                
        except Exception as e:
            logger.error(f"Failed to create patient: {e}")
            raise
    
    async def add_medical_report(self, patient_id: str, report_data: Dict[str, Any]) -> str:
        """
        Add a new medical report for a patient and trigger agent processing.
        This is the main entry point for new patient data.
        """
        try:
            # Save report to database
            with get_session() as db:
                # Verify patient exists
                patient = db.query(Patient).filter(Patient.id == patient_id).first()
                if not patient:
                    raise ValueError(f"Patient {patient_id} not found")
                
                # Create medical report
                report = MedicalReport(
                    patient_id=patient_id,
                    report_type=report_data["type"],
                    report_data=report_data["data"],
                    status="pending"
                )
                db.add(report)
                db.commit()
                db.refresh(report)
                
                logger.info(f"Added medical report {report.id} for patient {patient_id}")
            
            # Trigger planner to handle new patient data
            await self.planner.handle_new_patient_data(patient_id, report_data)
            
            return {
                "success": True,
                "report_id": report.id,
                "message": "Medical report added successfully"
            }
            
        except Exception as e:
            logger.error(f"Failed to add medical report for patient {patient_id}: {e}")
            raise
    
    async def get_patient(self, patient_id: str) -> Optional[Dict[str, Any]]:
        """Get patient information"""
        try:
            with get_session() as db:
                patient = db.query(Patient).filter(Patient.id == patient_id).first()
                if not patient:
                    return None
                
                return {
                    "id": patient.id,
                    "name": patient.name,
                    "date_of_birth": patient.date_of_birth.isoformat() if patient.date_of_birth else None,
                    "gender": patient.gender,
                    "contact_info": patient.contact_info,
                    "created_at": patient.created_at.isoformat(),
                    "updated_at": patient.updated_at.isoformat()
                }
                
        except Exception as e:
            logger.error(f"Failed to get patient {patient_id}: {e}")
            raise
    
    async def get_patient_reports(self, patient_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get medical reports for a patient"""
        try:
            with get_session() as db:
                reports = db.query(MedicalReport).filter(
                    MedicalReport.patient_id == patient_id
                ).order_by(desc(MedicalReport.created_at)).limit(limit).all()
                
                return [
                    {
                        "id": report.id,
                        "report_type": report.report_type,
                        "status": report.status,
                        "analysis_results": report.analysis_results,
                        "created_at": report.created_at.isoformat(),
                        "updated_at": report.updated_at.isoformat()
                    }
                    for report in reports
                ]
                
        except Exception as e:
            logger.error(f"Failed to get reports for patient {patient_id}: {e}")
            raise
    
    async def get_agent_sessions(self, patient_id: str) -> List[Dict[str, Any]]:
        """Get agent sessions for a patient"""
        try:
            with get_session() as db:
                sessions = db.query(AgentSession).filter(
                    AgentSession.patient_id == patient_id
                ).order_by(desc(AgentSession.created_at)).all()
                
                return [
                    {
                        "id": session.id,
                        "session_type": session.session_type,
                        "status": session.status,
                        "created_at": session.created_at.isoformat(),
                        "terminated_at": session.terminated_at.isoformat() if session.terminated_at else None,
                        "metadata": session.metadata
                    }
                    for session in sessions
                ]
                
        except Exception as e:
            logger.error(f"Failed to get agent sessions for patient {patient_id}: {e}")
            raise
    
    async def get_notifications(self, patient_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get notifications for a patient"""
        try:
            with get_session() as db:
                # Get notifications through agent sessions
                notifications = db.query(Notification).join(AgentSession).filter(
                    AgentSession.patient_id == patient_id
                ).order_by(desc(Notification.created_at)).limit(limit).all()
                
                return [
                    {
                        "id": notification.id,
                        "notification_type": notification.notification_type,
                        "message": notification.message,
                        "data": notification.data,
                        "status": notification.status,
                        "created_at": notification.created_at.isoformat(),
                        "sent_at": notification.sent_at.isoformat() if notification.sent_at else None
                    }
                    for notification in notifications
                ]
                
        except Exception as e:
            logger.error(f"Failed to get notifications for patient {patient_id}: {e}")
            raise
    
    async def update_report_status(self, report_id: str, status: str, analysis_results: Dict[str, Any] = None):
        """Update medical report status and analysis results"""
        try:
            with get_session() as db:
                report = db.query(MedicalReport).filter(MedicalReport.id == report_id).first()
                if not report:
                    raise ValueError(f"Report {report_id} not found")
                
                report.status = status
                if analysis_results:
                    report.analysis_results = analysis_results
                
                db.commit()
                logger.info(f"Updated report {report_id} status to {status}")
                
        except Exception as e:
            logger.error(f"Failed to update report {report_id}: {e}")
            raise
    
    async def get_pending_reports(self) -> List[Dict[str, Any]]:
        """Get all pending medical reports"""
        try:
            with get_session() as db:
                reports = db.query(MedicalReport).filter(
                    MedicalReport.status == "pending"
                ).all()
                
                return [
                    {
                        "id": report.id,
                        "patient_id": report.patient_id,
                        "report_type": report.report_type,
                        "report_data": report.report_data,
                        "created_at": report.created_at.isoformat()
                    }
                    for report in reports
                ]
                
        except Exception as e:
            logger.error(f"Failed to get pending reports: {e}")
            raise
    
    async def get_planner_status(self) -> Dict[str, Any]:
        """Get current planner status"""
        return self.planner.get_status()
    
    async def trigger_agent_cleanup(self, patient_id: str):
        """Manually trigger agent cleanup for a patient"""
        try:
            # This would be called if we need to manually clean up an agent
            # The planner will handle the actual cleanup
            logger.info(f"Triggering agent cleanup for patient {patient_id}")
            # Implementation would depend on specific cleanup requirements
            
        except Exception as e:
            logger.error(f"Failed to trigger cleanup for patient {patient_id}: {e}")
            raise
