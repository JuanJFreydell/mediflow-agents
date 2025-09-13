"""
Patient Subagent
Individual agent responsible for processing specific patient medical data and analysis.

Each subagent is created for a specific patient when new medical data arrives,
and has access to 4 specialized tools for comprehensive patient care.
"""

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass

from .tools.test_request_tools import TestRequestTools
from .tools.diagnose_api_tool import DiagnoseAPITool
from .tools.notification_tool import NotificationTool
from .tools.database_access_tool import DatabaseAccessTool

logger = logging.getLogger(__name__)

@dataclass
class SubagentConfig:
    """Configuration for patient subagent"""
    patient_id: str
    agent_id: str
    max_processing_time: int = 3600  # 1 hour
    notification_callback: Optional[Callable] = None


# 此文件已废弃 - PatientSubagent功能已合并到PatientAgent
# 请使用 agents/patient_agent.py

# class PatientSubagent:
    """
    Individual patient subagent with 4 specialized tools:
    1. Test Request Tools (Hepatitis, Blood tests)
    2. Diagnose Model API
    3. Notifications (Email/Message)
    4. Database Access
    """
    
    def __init__(self, config: SubagentConfig):
        self.config = config
        self.patient_id = config.patient_id
        self.agent_id = config.agent_id
        self.created_at = datetime.utcnow()
        self.status = "initializing"
        self.processing_queue = asyncio.Queue()
        self.is_running = False
        
        # Initialize tools
        self.test_tools = TestRequestTools(patient_id=self.patient_id)
        self.diagnose_tool = DiagnoseAPITool(patient_id=self.patient_id)
        self.notification_tool = NotificationTool(
            patient_id=self.patient_id,
            callback=config.notification_callback
        )
        self.database_tool = DatabaseAccessTool(patient_id=self.patient_id)
        
        logger.info(f"Patient subagent created for patient {self.patient_id}")
    
    async def start(self):
        """Start the subagent processing loop"""
        if self.is_running:
            logger.warning(f"Subagent for patient {self.patient_id} is already running")
            return
        
        self.is_running = True
        self.status = "active"
        logger.info(f"Starting subagent for patient {self.patient_id}")
        
        # Start processing loop
        asyncio.create_task(self._processing_loop())
        
        # Initialize patient data
        await self._initialize_patient_data()
    
    async def stop(self):
        """Stop the subagent"""
        logger.info(f"Stopping subagent for patient {self.patient_id}")
        self.is_running = False
        self.status = "terminated"
        
        # Send final notification
        await self.notification_tool.send_notification(
            notification_type="agent_terminated",
            message=f"Patient subagent for {self.patient_id} has been terminated",
            data={"termination_time": datetime.utcnow().isoformat()}
        )
    
    async def process_new_data(self, data: Dict[str, Any]):
        """Process new medical data for this patient"""
        logger.info(f"Queuing new data for patient {self.patient_id}: {data.get('type', 'unknown')}")
        await self.processing_queue.put(data)
    
    async def _processing_loop(self):
        """Main processing loop for handling medical data"""
        try:
            while self.is_running:
                try:
                    # Wait for new data with timeout
                    data = await asyncio.wait_for(
                        self.processing_queue.get(), 
                        timeout=30.0
                    )
                    
                    await self._process_medical_data(data)
                    
                except asyncio.TimeoutError:
                    # Periodic health check
                    await self._health_check()
                    continue
                    
                except Exception as e:
                    logger.error(f"Error in processing loop for patient {self.patient_id}: {e}")
                    await self.notification_tool.send_notification(
                        notification_type="processing_error",
                        message=f"Processing error: {str(e)}",
                        data={"error_type": type(e).__name__}
                    )
                    
        except Exception as e:
            logger.error(f"Critical error in subagent for patient {self.patient_id}: {e}")
            self.status = "error"
    
    async def _process_medical_data(self, data: Dict[str, Any]):
        """
        Process medical data using the 4 specialized tools
        
        Processing workflow:
        1. Store data in database
        2. Analyze if additional tests are needed
        3. Run diagnosis analysis
        4. Send notifications with results
        """
        try:
            logger.info(f"Processing medical data for patient {self.patient_id}")
            
            # Step 1: Store data in database
            storage_result = await self.database_tool.store_medical_data(data)
            
            # Step 2: Analyze if additional tests are needed
            test_recommendations = await self._analyze_test_requirements(data)
            
            # Step 3: Request additional tests if needed
            if test_recommendations:
                await self._request_additional_tests(test_recommendations)
            
            # Step 4: Run comprehensive diagnosis
            diagnosis_result = await self.diagnose_tool.analyze_patient_data(data)
            
            # Step 5: Store diagnosis results
            await self.database_tool.store_analysis_results(diagnosis_result)
            
            # Step 6: Send notifications
            await self._send_completion_notifications(diagnosis_result)
            
            logger.info(f"Completed processing for patient {self.patient_id}")
            
        except Exception as e:
            logger.error(f"Error processing medical data for patient {self.patient_id}: {e}")
            await self.notification_tool.send_notification(
                notification_type="processing_error",
                message=f"Failed to process medical data: {str(e)}",
                data={"original_data": data, "error": str(e)}
            )
    
    async def _analyze_test_requirements(self, data: Dict[str, Any]) -> List[str]:
        """Analyze if additional tests are required based on current data"""
        recommendations = []
        
        # Get patient's medical history and current symptoms
        patient_history = await self.database_tool.get_patient_medical_history()
        
        # Use test tools to get recommendations based on clinical data
        test_recommendations = await self.test_tools.get_test_recommendations(data)
        recommendations.extend(test_recommendations)
        
        # Additional logic based on specific findings
        data_type = data.get('type', '').lower()
        symptoms = data.get('symptoms', [])
        vital_signs = data.get('vital_signs', {})
        
        # Cardiac-related tests
        if any(symptom in ['chest_pain', 'chest_pressure', 'shortness_of_breath'] for symptom in symptoms):
            if 'troponin' not in recommendations:
                recommendations.append('troponin')
        
        # Infection/sepsis-related tests
        temp = vital_signs.get('temperature', 0)
        if temp > 38.3 or 'fever' in symptoms:
            if 'blood_cultures' not in recommendations:
                recommendations.append('blood_cultures')
            if any(symptom in ['altered_mental_status', 'hypotension'] for symptom in symptoms):
                if 'lactate' not in recommendations:
                    recommendations.append('lactate')
        
        # Respiratory symptoms
        if any(symptom in ['cough', 'sore_throat', 'rhinorrhea'] for symptom in symptoms):
            if 'respiratory_pcr' not in recommendations:
                recommendations.append('respiratory_pcr')
        
        # Thrombosis risk
        if any(symptom in ['leg_swelling', 'pleuritic_chest_pain', 'hemoptysis'] for symptom in symptoms):
            if 'd_dimer' not in recommendations:
                recommendations.append('d_dimer')
        
        return recommendations
    
    async def _request_additional_tests(self, test_types: List[str]):
        """Request additional medical tests"""
        for test_type in test_types:
            try:
                if test_type == 'troponin':
                    await self.test_tools.request_troponin_test()
                elif test_type == 'd_dimer':
                    await self.test_tools.request_d_dimer_test()
                elif test_type == 'lactate':
                    await self.test_tools.request_lactate_test()
                elif test_type == 'blood_cultures':
                    await self.test_tools.request_blood_culture_test()
                elif test_type == 'respiratory_pcr':
                    await self.test_tools.request_respiratory_pcr_test()
                    
                # Notify about test request
                await self.notification_tool.send_notification(
                    notification_type="test_requested",
                    message=f"Additional {test_type} requested for patient",
                    data={"test_type": test_type}
                )
                
            except Exception as e:
                logger.error(f"Failed to request {test_type} for patient {self.patient_id}: {e}")
    
    async def _send_completion_notifications(self, diagnosis_result: Dict[str, Any]):
        """Send completion notifications with diagnosis results"""
        try:
            # Get patient information
            patient_info = await self.database_tool.get_patient_info()
            patient_name = patient_info.get('name', 'Patient')
            
            # Extract result content from diagnosis analysis
            result_content = self._extract_result_content(diagnosis_result)
            
            # Send email to patient using new build_email function
            await self.notification_tool.send_result_email_notification(
                patient_name=patient_name,
                result=result_content
            )
            
            # Also send to healthcare provider (legacy format for provider)
            await self.notification_tool.send_email_notification(
                recipient_type="healthcare_provider",
                subject=f"Medical Analysis Complete - Patient {patient_name}",
                content=self._format_medical_report(diagnosis_result)
            )
            
        except Exception as e:
            logger.error(f"Failed to send completion notifications: {e}")
    
    def _extract_result_content(self, diagnosis_result: Dict[str, Any]) -> str:
        """
        Extract result content from diagnosis analysis to determine email type
        """
        # Check if the analysis indicates further help or tests are needed
        analysis_text = str(diagnosis_result.get('analysis_result', ''))
        
        if '<need further help>' in analysis_text:
            return '<need further help>'
        elif '<need further test>' in analysis_text:
            # Extract recommended tests
            recommended_tests = diagnosis_result.get('analysis_result', {}).get('recommended_tests', [])
            if recommended_tests:
                test_list = ', '.join(recommended_tests)
                return f'<need further test>\nRecommended tests: {test_list}'
            else:
                return '<need further test>\nAdditional testing recommended'
        else:
            # Normal result that can be explained
            summary = diagnosis_result.get('analysis_result', {}).get('summary', '')
            findings = diagnosis_result.get('analysis_result', {}).get('findings', '')
            recommendations = diagnosis_result.get('analysis_result', {}).get('recommendations', '')
            
            result_text = []
            if summary:
                result_text.append(f"Summary: {summary}")
            if findings:
                result_text.append(f"Findings: {findings}")
            if recommendations:
                result_text.append(f"Recommendations: {recommendations}")
            
            return '\n'.join(result_text) if result_text else 'Analysis completed. Please consult with your healthcare provider.'
    
    def _format_medical_report(self, diagnosis_result: Dict[str, Any]) -> str:
        """Format diagnosis result into medical report"""
        report = f"""
Medical Analysis Report - Patient ID: {self.patient_id}
Generated: {datetime.utcnow().isoformat()}

DIAGNOSIS SUMMARY:
{diagnosis_result.get('summary', 'No summary available')}

FINDINGS:
{diagnosis_result.get('findings', 'No specific findings')}

RECOMMENDATIONS:
{diagnosis_result.get('recommendations', 'No specific recommendations')}

RISK FACTORS:
{diagnosis_result.get('risk_factors', 'None identified')}

FOLLOW-UP:
{diagnosis_result.get('follow_up', 'Standard follow-up recommended')}
        """
        return report.strip()
    
    async def _initialize_patient_data(self):
        """Initialize patient data and send startup notification"""
        try:
            patient_info = await self.database_tool.get_patient_info()
            
            await self.notification_tool.send_notification(
                notification_type="agent_initialized",
                message=f"Patient subagent initialized for {patient_info.get('name', 'Unknown')}",
                data={
                    "agent_id": self.agent_id,
                    "patient_id": self.patient_id,
                    "initialization_time": self.created_at.isoformat()
                }
            )
            
        except Exception as e:
            logger.error(f"Failed to initialize patient data for {self.patient_id}: {e}")
    
    async def _health_check(self):
        """Periodic health check and maintenance"""
        # Check if agent has been running too long
        running_time = (datetime.utcnow() - self.created_at).total_seconds()
        
        if running_time > self.config.max_processing_time:
            logger.warning(f"Subagent for patient {self.patient_id} has been running for {running_time}s")
            await self.notification_tool.send_notification(
                notification_type="agent_timeout_warning",
                message="Subagent has been running for extended period",
                data={"running_time_seconds": running_time}
            )
    
    
    def get_status(self) -> Dict[str, Any]:
        """Get current status of the subagent"""
        return {
            "agent_id": self.agent_id,
            "patient_id": self.patient_id,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "is_running": self.is_running,
            "queue_size": self.processing_queue.qsize(),
            "tools_status": {
                "test_tools": self.test_tools.get_status(),
                "diagnose_tool": self.diagnose_tool.get_status(),
                "notification_tool": self.notification_tool.get_status(),
                "database_tool": self.database_tool.get_status()
            }
        }