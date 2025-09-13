from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from typing import Dict, List, Any, Optional
from pydantic import BaseModel
from datetime import datetime
import logging

from services import PatientService
from services.gemini_service import GeminiService
from agents.planner import MedicalAgentPlanner
from database import get_session

logger = logging.getLogger(__name__)

# Pydantic models for API requests/responses
class PatientCreateRequest(BaseModel):
    name: str
    date_of_birth: Optional[str] = None
    gender: Optional[str] = None
    contact_info: Optional[Dict[str, Any]] = {}

class MedicalReportRequest(BaseModel):
    patient_id: str
    report_type: str
    report_data: Dict[str, Any]

class PatientResponse(BaseModel):
    id: str
    name: str
    date_of_birth: Optional[str]
    gender: Optional[str]
    contact_info: Optional[Dict[str, Any]]
    created_at: str
    updated_at: str

class MedicalReportResponse(BaseModel):
    id: str
    report_type: str
    status: str
    analysis_results: Optional[Dict[str, Any]]
    created_at: str
    updated_at: str

class PlannerStatusResponse(BaseModel):
    is_running: bool
    active_agents: int
    pending_actions: int
    agent_list: List[str]

class ApiKeyRequest(BaseModel):
    api_key: str

class ApiKeyResponse(BaseModel):
    success: bool
    message: str

# Create router
router = APIRouter()

# Templates
templates = Jinja2Templates(directory="templates")

# Activity log for dashboard
activity_log = []

def add_activity(event: str, details: str, activity_type: str = "info"):
    """Add activity to the log for dashboard display"""
    activity_log.append({
        "timestamp": datetime.utcnow().isoformat(),
        "event": event,
        "details": details,
        "type": activity_type
    })
    # Keep only last 100 items
    if len(activity_log) > 100:
        activity_log.pop(0)

# Global instances (in production, this would be managed by dependency injection)
planner: Optional[MedicalAgentPlanner] = None
patient_service: Optional[PatientService] = None
gemini_service: Optional[GeminiService] = None

async def get_planner() -> MedicalAgentPlanner:
    """Dependency to get the planner instance"""
    global planner
    if planner is None:
        raise HTTPException(status_code=503, detail="Planner not initialized")
    return planner

async def get_patient_service() -> PatientService:
    """Dependency to get the patient service"""
    global patient_service
    if patient_service is None:
        raise HTTPException(status_code=503, detail="Patient service not initialized")
    return patient_service

async def get_gemini_service() -> GeminiService:
    """Dependency to get the Gemini service"""
    global gemini_service
    if gemini_service is None:
        gemini_service = GeminiService()
    return gemini_service

@router.on_event("startup")
async def startup_event():
    """Initialize the planner and patient service on startup"""
    global planner, patient_service, gemini_service
    try:
        # Initialize Gemini service
        gemini_service = GeminiService()
        
        planner = MedicalAgentPlanner()
        patient_service = PatientService(planner)
        
        # Set up notification callback for patient agents
        async def notification_callback(patient_id: str, notification_type: str, message: str, data: Dict[str, Any]):
            """Handle notifications from patient agents"""
            logger.info(f"Received notification for patient {patient_id}: {notification_type} - {message}")
            # Add to activity log for dashboard
            add_activity(f"Agent Notification: {notification_type}", f"Patient {patient_id[:8]}... - {message}", "info")
            # The planner will handle the notification processing
        
        # Start the planner
        await planner.start()
        logger.info("Medical Agent Planner started successfully")
        add_activity("System Startup", "Medical Agent Planner initialized and started", "success")
        
    except Exception as e:
        logger.error(f"Failed to initialize planner: {e}")
        add_activity("System Error", f"Failed to initialize planner: {str(e)}", "error")
        raise

@router.on_event("shutdown")
async def shutdown_event():
    """Clean up resources on shutdown"""
    global planner
    if planner:
        await planner.stop()
        logger.info("Medical Agent Planner stopped")

# Patient endpoints
@router.post("/patients", response_model=PatientResponse)
async def create_patient(
    patient_data: PatientCreateRequest,
    service: PatientService = Depends(get_patient_service)
):
    """Create a new patient"""
    try:
        patient_dict = patient_data.dict()
        if patient_dict.get("date_of_birth"):
            patient_dict["date_of_birth"] = datetime.fromisoformat(patient_dict["date_of_birth"])
        
        patient_id = await service.create_patient(patient_dict)
        patient = await service.get_patient(patient_id)
        
        # Add to activity log
        add_activity("Patient Created", f"New patient {patient['name']} (ID: {patient_id[:8]}...)", "success")
        
        return PatientResponse(**patient)
        
    except Exception as e:
        logger.error(f"Failed to create patient: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/patients/{patient_id}", response_model=PatientResponse)
async def get_patient(
    patient_id: str,
    service: PatientService = Depends(get_patient_service)
):
    """Get patient information"""
    try:
        patient = await service.get_patient(patient_id)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        return PatientResponse(**patient)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get patient {patient_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Medical report endpoints
@router.post("/patients/{patient_id}/reports", response_model=Dict[str, str])
async def add_medical_report(
    patient_id: str,
    report_data: MedicalReportRequest,
    service: PatientService = Depends(get_patient_service)
):
    """
    Add a new medical report for a patient.
    This triggers the AI agent processing pipeline.
    """
    try:
        # Validate patient exists
        patient = await service.get_patient(patient_id)
        if not patient:
            raise HTTPException(status_code=404, detail="Patient not found")
        
        # Add the report and trigger processing
        report_dict = {
            "type": report_data.report_type,
            "data": report_data.report_data
        }
        
        report_id = await service.add_medical_report(patient_id, report_dict)
        
        # Add to activity log
        add_activity("Medical Report Added", f"New {report_data.report_type} report for patient {patient_id[:8]}... (Report: {report_id[:8]}...)", "info")
        
        return {
            "message": "Medical report added and processing started",
            "report_id": report_id,
            "patient_id": patient_id
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to add medical report for patient {patient_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/patients/{patient_id}/reports", response_model=List[MedicalReportResponse])
async def get_patient_reports(
    patient_id: str,
    limit: int = 10,
    service: PatientService = Depends(get_patient_service)
):
    """Get medical reports for a patient"""
    try:
        reports = await service.get_patient_reports(patient_id, limit)
        return [MedicalReportResponse(**report) for report in reports]
        
    except Exception as e:
        logger.error(f"Failed to get reports for patient {patient_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/patients/{patient_id}/notifications", response_model=List[Dict[str, Any]])
async def get_patient_notifications(
    patient_id: str,
    limit: int = 10,
    service: PatientService = Depends(get_patient_service)
):
    """Get notifications for a patient"""
    try:
        notifications = await service.get_notifications(patient_id, limit)
        return notifications
        
    except Exception as e:
        logger.error(f"Failed to get notifications for patient {patient_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Planner status endpoints
@router.get("/planner/status", response_model=PlannerStatusResponse)
async def get_planner_status(
    planner_instance: MedicalAgentPlanner = Depends(get_planner)
):
    """Get current planner status"""
    try:
        status = planner_instance.get_status()
        return PlannerStatusResponse(**status)
        
    except Exception as e:
        logger.error(f"Failed to get planner status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/planner/agents", response_model=List[Dict[str, Any]])
async def get_active_agents(
    planner_instance: MedicalAgentPlanner = Depends(get_planner)
):
    """Get information about active agents"""
    try:
        agents_info = []
        for patient_id, agent in planner_instance.active_agents.items():
            agents_info.append(agent.get_status())
        
        return agents_info
        
    except Exception as e:
        logger.error(f"Failed to get active agents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Health check endpoint
@router.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": "medical-agent-system"
    }

# API Key Management endpoints
@router.get("/config/api-key", response_class=HTMLResponse)
async def api_key_management_page(request: Request):
    """Serve the API key management page"""
    return templates.TemplateResponse("api_key_management.html", {"request": request})

@router.post("/config/api-key", response_model=ApiKeyResponse)
async def save_api_key(
    api_key_data: ApiKeyRequest,
    gemini_service: GeminiService = Depends(get_gemini_service)
):
    """Save and validate the Gemini API key"""
    try:
        # Set the API key in the service
        gemini_service.set_api_key(api_key_data.api_key)
        
        # Test the API key
        test_result = await gemini_service.test_connection()
        
        if test_result["success"]:
            # Update environment variable
            import os
            os.environ['GEMINI_API_KEY'] = api_key_data.api_key
            
            return ApiKeyResponse(
                success=True,
                message="API key saved and validated successfully"
            )
        else:
            return ApiKeyResponse(
                success=False,
                message=f"API key validation failed: {test_result['message']}"
            )
            
    except Exception as e:
        logger.error(f"Failed to save API key: {e}")
        return ApiKeyResponse(
            success=False,
            message=f"Failed to save API key: {str(e)}"
        )

@router.post("/config/test-api")
async def test_api_connection(
    api_key_data: ApiKeyRequest,
    gemini_service: GeminiService = Depends(get_gemini_service)
):
    """Test the Gemini API connection"""
    try:
        # Create a temporary service instance with the provided API key
        test_service = GeminiService(api_key_data.api_key)
        
        # Test the connection
        result = await test_service.test_connection()
        
        return result
        
    except Exception as e:
        logger.error(f"API connection test failed: {e}")
        return {
            "success": False,
            "message": str(e)
        }

@router.post("/config/test-medical-analysis")
async def test_medical_analysis(
    request_data: Dict[str, Any],
    gemini_service: GeminiService = Depends(get_gemini_service)
):
    """Test medical analysis with sample data"""
    try:
        api_key = request_data.get("api_key")
        test_data = request_data.get("test_data", {})
        
        if not api_key:
            return {
                "success": False,
                "message": "API key is required"
            }
        
        # Create a temporary service instance
        test_service = GeminiService(api_key)
        
        # Perform medical analysis
        result = await test_service.analyze_medical_data(
            test_data.get("type", "blood_test"),
            test_data.get("data", {})
        )
        
        return result
        
    except Exception as e:
        logger.error(f"Medical analysis test failed: {e}")
        return {
            "success": False,
            "message": str(e)
        }

@router.get("/config/gemini-status")
async def get_gemini_status(
    gemini_service: GeminiService = Depends(get_gemini_service)
):
    """Get Gemini service status"""
    try:
        status = gemini_service.get_status()
        return {
            "success": True,
            "status": status
        }
        
    except Exception as e:
        logger.error(f"Failed to get Gemini status: {e}")
        return {
            "success": False,
            "message": str(e)
        }

# Example data endpoints for testing
@router.post("/test/trigger-processing")
async def trigger_test_processing(
    service: PatientService = Depends(get_patient_service)
):
    """Trigger test processing with sample data"""
    try:
        # Create a test patient
        patient_data = {
            "name": "Test Patient",
            "date_of_birth": "1990-01-01",
            "gender": "M",
            "contact_info": {"email": "test@example.com"}
        }
        
        patient_id = await service.create_patient(patient_data)
        
        # Add a test medical report
        report_data = {
            "type": "blood_test",
            "data": {
                "hemoglobin": 14.5,
                "wbc": 7500,
                "platelets": 280000,
                "glucose": 95
            }
        }
        
        report_id = await service.add_medical_report(patient_id, report_data)
        
        # Add to activity log
        add_activity("Test Processing Triggered", f"Test patient and blood test created (Patient: {patient_id[:8]}..., Report: {report_id[:8]}...)", "warning")
        
        return {
            "message": "Test processing triggered",
            "patient_id": patient_id,
            "report_id": report_id
        }
        
    except Exception as e:
        logger.error(f"Failed to trigger test processing: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Dashboard endpoints
@router.get("/dashboard", response_class=HTMLResponse)
async def dashboard(request: Request):
    """Serve the main dashboard page"""
    return templates.TemplateResponse("dashboard.html", {"request": request})

@router.get("/dashboard/activity")
async def get_activity_log():
    """Get recent activity log for dashboard"""
    # Return last 50 activities in reverse chronological order
    return sorted(activity_log[-50:], key=lambda x: x['timestamp'], reverse=True)

@router.get("/dashboard/stats")
async def get_dashboard_stats():
    """Get dashboard statistics"""
    try:
        # Get planner status
        planner_status = {}
        if planner:
            planner_status = planner.get_status()
        
        # Get activity statistics
        activity_stats = {
            "total_activities": len(activity_log),
            "recent_activities": len([a for a in activity_log[-20:] if a]),
            "last_activity": activity_log[-1]['timestamp'] if activity_log else None
        }
        
        return {
            "planner_status": planner_status,
            "activity_stats": activity_stats,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get dashboard stats: {e}")
        return {
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat()
        }

@router.post("/dashboard/clear-activity")
async def clear_activity_log():
    """Clear the activity log"""
    try:
        global activity_log
        activity_log.clear()
        add_activity("Activity Log Cleared", "Dashboard activity log cleared by user", "info")
        return {"message": "Activity log cleared successfully"}
    except Exception as e:
        logger.error(f"Failed to clear activity log: {e}")
        return {"error": str(e)}
