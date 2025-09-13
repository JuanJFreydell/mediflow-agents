import asyncio
import logging
from typing import Dict, Optional, Any, Callable, List
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import json
import uuid

from database import get_session, Patient, MedicalReport, AgentSession
from config import settings
from services.gemini_service import GeminiService

logger = logging.getLogger(__name__)

class AgentStatus(Enum):
    INITIALIZING = "initializing"
    ACTIVE = "active"
    PROCESSING = "processing"
    COMPLETED = "completed"
    ERROR = "error"
    TERMINATED = "terminated"

@dataclass
class AnalysisResult:
    patient_id: str
    report_type: str
    findings: Dict[str, Any]
    recommendations: List[str]
    risk_level: str  # low, medium, high, critical
    confidence_score: float  # 0.0 to 1.0
    analysis_timestamp: datetime
    metadata: Dict[str, Any] = None

class PatientAgent:
    """
    Patient Subagent - 永久context agent
    
    输入: patient_id (作为永久context存在)
    功能: 使用patient_id调取database相关数据，协调3个工具
    职责:
    1. 接收patient_id作为永久context
    2. 调用3个工具按顺序处理
    3. 返回工具使用状态给主模型
    4. 处理cancel指令
    """
    
    def __init__(self, patient_id: str):
        self.patient_id = patient_id  # 永久context
        self.status = AgentStatus.INITIALIZING
        self.created_at = datetime.utcnow()
        self.last_activity = datetime.utcnow()
        self.analysis_results: List[AnalysisResult] = []
        self.has_sent_final_notification = False
        
        # 初始化3个工具
        from .tools.diagnose_api_tool import DiagnoseAPITool
        from .tools.test_request_tools import TestRequestTools
        from .tools.notification_tool import NotificationTool
        from .tools.database_access_tool import DatabaseAccessTool
        
        self.diagnose_tool = DiagnoseAPITool(patient_id)
        self.test_request_tool = TestRequestTools(patient_id)
        self.notification_tool = NotificationTool(patient_id)
        self.database_tool = DatabaseAccessTool(patient_id)
        self.notification_callback: Optional[Callable] = None
        self.processing_task: Optional[asyncio.Task] = None
        self.agent_id = str(uuid.uuid4())
        self.gemini_service: Optional[GeminiService] = None
        
        # 工具使用状态 (返回给主模型)
        self.tool_status = {
            "diagnose_tool": {"called": False, "status": "pending", "result": None},
            "test_request_tool": {"called": False, "status": "pending", "result": None}, 
            "notification_tool": {"called": False, "status": "pending", "result": None}
        }
        
        logger.info(f"Patient Agent initialized for patient {patient_id} (永久context)")
    
    async def start(self):
        """启动Patient Agent"""
        try:
            await self.initialize()
            logger.info(f"Patient Agent {self.patient_id} started successfully")
        except Exception as e:
            logger.error(f"Failed to start Patient Agent {self.patient_id}: {e}")
            raise
    
    async def stop(self):
        """停止Patient Agent"""
        try:
            await self.terminate()
            logger.info(f"Patient Agent {self.patient_id} stopped successfully")
        except Exception as e:
            logger.error(f"Failed to stop Patient Agent {self.patient_id}: {e}")
    
    async def process_medical_data(self, medical_data: Dict[str, Any]):
        """
        处理医疗数据 - 按顺序调用3个工具
        
        工具调用顺序:
        1. Diagnose Tool: {medical_history}{patient_data} -> [conclusion] 或 <need further help>/<need further test>
        2. Test Request Tool: [conclusion] -> <need further test> <test label> 或 <no further test>
        3. Notification Tool: patient_id里的email -> 发送真实邮件
        """
        try:
            logger.info(f"开始处理患者 {self.patient_id} 的医疗数据")
            self.status = AgentStatus.PROCESSING
            
            # 第一步: 获取患者数据和医疗历史
            patient_data, medical_history = await self._get_patient_context()
            
            # 第二步: 调用Diagnose Tool
            diagnose_result = await self._call_diagnose_tool(medical_history, patient_data, medical_data)
            
            # 第三步: 调用Test Request Tool (如果需要)
            test_result = await self._call_test_request_tool(diagnose_result)
            
            # 第四步: 调用Notification Tool
            notification_result = await self._call_notification_tool(diagnose_result)
            
            self.status = AgentStatus.COMPLETED
            self.has_sent_final_notification = True
            
            logger.info(f"完成患者 {self.patient_id} 的医疗数据处理")
            
            return self.get_tool_status()
            
        except Exception as e:
            logger.error(f"处理患者 {self.patient_id} 数据时出错: {e}")
            self.status = AgentStatus.ERROR
            raise
    
    async def _get_patient_context(self):
        """使用patient_id从database获取患者数据和医疗历史"""
        try:
            # 使用database_tool获取患者信息
            patient_data = await self.database_tool.get_patient_info()
            medical_history = await self.database_tool.get_patient_medical_history()
            
            return patient_data, medical_history
            
        except Exception as e:
            logger.error(f"获取患者 {self.patient_id} 数据失败: {e}")
            return {}, []
    
    async def _call_diagnose_tool(self, medical_history: List, patient_data: Dict, current_data: Dict):
        """
        调用Diagnose Tool
        输入: {medical_history}{patient_data}
        输出: [your conclusion] 或 <need further help> 或 <need further test>
        """
        try:
            self.tool_status["diagnose_tool"]["called"] = True
            self.tool_status["diagnose_tool"]["status"] = "running"
            
            # 准备输入数据
            combined_data = {
                "medical_history": medical_history,
                "patient_data": patient_data,
                "current_findings": current_data
            }
            
            # 调用诊断工具
            result = await self.diagnose_tool.analyze_patient_data(combined_data)
            
            # 更新工具状态
            self.tool_status["diagnose_tool"]["status"] = "completed"
            self.tool_status["diagnose_tool"]["result"] = result
            
            logger.info(f"Diagnose Tool 完成，患者 {self.patient_id}")
            
            return result
            
        except Exception as e:
            self.tool_status["diagnose_tool"]["status"] = "error"
            self.tool_status["diagnose_tool"]["result"] = f"Error: {str(e)}"
            logger.error(f"Diagnose Tool 失败，患者 {self.patient_id}: {e}")
            raise
    
    async def _call_test_request_tool(self, diagnose_result: Dict):
        """
        调用Test Request Tool
        输入: [your conclusion] from diagnose tool
        输出: <need further test> <test label> 或 <no further test>
        """
        try:
            self.tool_status["test_request_tool"]["called"] = True
            self.tool_status["test_request_tool"]["status"] = "running"
            
            # 提取conclusion
            conclusion = self._extract_conclusion(diagnose_result)
            
            # 检查是否需要进一步测试
            if "<need further test>" in str(diagnose_result):
                # 基于诊断结果推荐测试
                test_recommendations = await self.test_request_tool.get_test_recommendations(
                    diagnose_result.get("analysis_result", {})
                )
                
                if test_recommendations:
                    # 请求推荐的测试
                    for test_type in test_recommendations:
                        await self._request_specific_test(test_type)
                    
                    result = f"<need further test> {', '.join(test_recommendations)}"
                else:
                    result = "<no further test>"
            else:
                result = "<no further test>"
            
            # 更新工具状态
            self.tool_status["test_request_tool"]["status"] = "completed"
            self.tool_status["test_request_tool"]["result"] = result
            
            logger.info(f"Test Request Tool 完成，患者 {self.patient_id}: {result}")
            
            return result
            
        except Exception as e:
            self.tool_status["test_request_tool"]["status"] = "error"
            self.tool_status["test_request_tool"]["result"] = f"Error: {str(e)}"
            logger.error(f"Test Request Tool 失败，患者 {self.patient_id}: {e}")
            return "<no further test>"
    
    async def _call_notification_tool(self, diagnose_result: Dict):
        """
        调用Notification Tool
        输入: patient_id里的email
        输出: 真实的邮件发送
        """
        try:
            self.tool_status["notification_tool"]["called"] = True
            self.tool_status["notification_tool"]["status"] = "running"
            
            # 获取患者信息
            patient_info = await self.database_tool.get_patient_info()
            patient_name = patient_info.get('name', 'Patient')
            
            # 提取结果内容用于邮件
            result_content = self._extract_result_for_email(diagnose_result)
            
            # 发送邮件
            email_result = await self.notification_tool.send_result_email_notification(
                patient_name=patient_name,
                result=result_content
            )
            
            # 更新工具状态
            self.tool_status["notification_tool"]["status"] = "completed"
            self.tool_status["notification_tool"]["result"] = email_result
            
            logger.info(f"Notification Tool 完成，患者 {self.patient_id}: 邮件发送状态 {email_result.get('success')}")
            
            return email_result
            
        except Exception as e:
            self.tool_status["notification_tool"]["status"] = "error"
            self.tool_status["notification_tool"]["result"] = f"Error: {str(e)}"
            logger.error(f"Notification Tool 失败，患者 {self.patient_id}: {e}")
            return {"success": False, "error": str(e)}
    
    async def _request_specific_test(self, test_type: str):
        """请求特定类型的测试"""
        try:
            if test_type == 'troponin':
                await self.test_request_tool.request_troponin_test()
            elif test_type == 'd_dimer':
                await self.test_request_tool.request_d_dimer_test()
            elif test_type == 'lactate':
                await self.test_request_tool.request_lactate_test()
            elif test_type == 'blood_cultures':
                await self.test_request_tool.request_blood_culture_test()
            elif test_type == 'respiratory_pcr':
                await self.test_request_tool.request_respiratory_pcr_test()
                
        except Exception as e:
            logger.error(f"请求 {test_type} 测试失败: {e}")
    
    def _extract_conclusion(self, diagnose_result: Dict) -> str:
        """从诊断结果中提取conclusion"""
        analysis_result = diagnose_result.get("analysis_result", {})
        
        if isinstance(analysis_result, dict):
            return analysis_result.get("clinical_impression", "No conclusion available")
        else:
            return str(analysis_result)
    
    def _extract_result_for_email(self, diagnose_result: Dict) -> str:
        """提取结果内容用于邮件生成"""
        analysis_result = diagnose_result.get("analysis_result", {})
        
        if "<need further help>" in str(analysis_result):
            return "<need further help>"
        elif "<need further test>" in str(analysis_result):
            return "<need further test>"
        else:
            # 正常结果
            conclusion = self._extract_conclusion(diagnose_result)
            return conclusion
    
    def get_tool_status(self) -> Dict:
        """返回工具使用状态给主模型"""
        return {
            "patient_id": self.patient_id,
            "agent_status": self.status.value,
            "tools_status": self.tool_status,
            "processing_complete": self.has_sent_final_notification,
            "timestamp": datetime.utcnow().isoformat()
        }

    async def initialize(self):
        """Initialize the patient agent"""
        try:
            self.status = AgentStatus.ACTIVE
            self.last_activity = datetime.utcnow()
            
            # Initialize Gemini service
            self.gemini_service = GeminiService()
            
            # Load patient data from database
            await self._load_patient_data()
            
            logger.info(f"PatientAgent {self.agent_id} initialized successfully")
            
        except Exception as e:
            self.status = AgentStatus.ERROR
            logger.error(f"Failed to initialize PatientAgent {self.agent_id}: {e}")
            raise
    
    async def _load_patient_data(self):
        """Load patient data from database"""
        with get_session() as db:
            patient = db.query(Patient).filter(Patient.id == self.patient_id).first()
            if not patient:
                raise ValueError(f"Patient {self.patient_id} not found in database")
            
            # Store patient info for reference
            self.patient_info = {
                "id": patient.id,
                "name": patient.name,
                "date_of_birth": patient.date_of_birth,
                "gender": patient.gender,
                "contact_info": patient.contact_info
            }
    
    async def process_medical_data(self, report_data: Dict[str, Any]):
        """
        Process medical examination report data.
        This is the main processing function that analyzes the medical data.
        """
        if self.status != AgentStatus.ACTIVE:
            raise RuntimeError(f"Agent is not in active state: {self.status}")
        
        try:
            self.status = AgentStatus.PROCESSING
            self.last_activity = datetime.utcnow()
            
            logger.info(f"Processing medical data for patient {self.patient_id}")
            
            # Start processing task
            self.processing_task = asyncio.create_task(self._process_reports(report_data))
            await self.processing_task
            
        except Exception as e:
            self.status = AgentStatus.ERROR
            logger.error(f"Error processing medical data for patient {self.patient_id}: {e}")
            await self._send_notification("error", f"Processing failed: {str(e)}")
            raise
    
    async def _process_reports(self, report_data: Dict[str, Any]):
        """Process individual medical reports"""
        try:
            # Extract report type and data
            report_type = report_data.get("type", "unknown")
            raw_data = report_data.get("data", {})
            
            # Perform AI analysis
            analysis_result = await self._analyze_medical_data(report_type, raw_data)
            
            # Store analysis result
            self.analysis_results.append(analysis_result)
            
            # Save to database
            await self._save_analysis_result(analysis_result)
            
            # Generate recommendations
            recommendations = await self._generate_recommendations(analysis_result)
            
            # Update status
            self.status = AgentStatus.COMPLETED
            self.last_activity = datetime.utcnow()
            
            # Send completion notification
            notification_data = {
                "type": "analysis_complete",
                "message": f"Medical analysis completed for patient {self.patient_id}",
                "data": {
                    "analysis_result": {
                        "report_type": analysis_result.report_type,
                        "risk_level": analysis_result.risk_level,
                        "confidence_score": analysis_result.confidence_score,
                        "findings": analysis_result.findings,
                        "recommendations": recommendations
                    }
                }
            }
            
            await self._send_notification("analysis_complete", notification_data["message"], notification_data["data"])
            
            logger.info(f"Successfully processed medical data for patient {self.patient_id}")
            
        except Exception as e:
            self.status = AgentStatus.ERROR
            logger.error(f"Error in report processing for patient {self.patient_id}: {e}")
            await self._send_notification("error", f"Report processing failed: {str(e)}")
            raise
    
    async def _analyze_medical_data(self, report_type: str, raw_data: Dict[str, Any]) -> AnalysisResult:
        """
        Perform AI analysis on medical data using Gemini AI.
        This is the main AI analysis function.
        """
        logger.info(f"Analyzing {report_type} data for patient {self.patient_id}")
        
        try:
            # Use Gemini AI for analysis if available
            if self.gemini_service and self.gemini_service.client:
                logger.info("Using Gemini AI for medical analysis")
                
                # Perform AI analysis
                analysis_result = await self.gemini_service.analyze_medical_data(report_type, raw_data)
                
                if analysis_result["success"]:
                    analysis = analysis_result["analysis"]
                    
                    return AnalysisResult(
                        patient_id=self.patient_id,
                        report_type=report_type,
                        findings=analysis.get("findings", {}),
                        recommendations=analysis.get("recommendations", []),
                        risk_level=analysis.get("risk_assessment", {}).get("risk_level", "medium"),
                        confidence_score=analysis.get("confidence_score", 0.8),
                        analysis_timestamp=datetime.utcnow(),
                        metadata={
                            "agent_id": self.agent_id,
                            "ai_model": "gemini",
                            "raw_analysis": analysis_result.get("raw_response", "")
                        }
                    )
                else:
                    logger.warning(f"Gemini analysis failed: {analysis_result['message']}, falling back to rule-based analysis")
            
            # Fallback to rule-based analysis if Gemini is not available or fails
            logger.info("Using rule-based analysis as fallback")
            return await self._rule_based_analysis(report_type, raw_data)
            
        except Exception as e:
            logger.error(f"AI analysis failed: {e}, falling back to rule-based analysis")
            return await self._rule_based_analysis(report_type, raw_data)
    
    async def _rule_based_analysis(self, report_type: str, raw_data: Dict[str, Any]) -> AnalysisResult:
        """Fallback rule-based analysis when AI is not available"""
        logger.info(f"Performing rule-based analysis for {report_type}")
        
        # Simulate processing time
        await asyncio.sleep(1)
        
        # Rule-based analysis logic
        findings = {}
        risk_level = "low"
        confidence_score = 0.7
        
        # Example analysis based on report type
        if report_type == "blood_test":
            findings = self._analyze_blood_test(raw_data)
            risk_level = self._assess_blood_test_risk(findings)
        elif report_type == "xray":
            findings = self._analyze_xray(raw_data)
            risk_level = self._assess_xray_risk(findings)
        elif report_type == "mri":
            findings = self._analyze_mri(raw_data)
            risk_level = self._assess_mri_risk(findings)
        else:
            findings = {"general_analysis": "Standard medical data analysis performed"}
        
        return AnalysisResult(
            patient_id=self.patient_id,
            report_type=report_type,
            findings=findings,
            recommendations=[],  # Will be filled by generate_recommendations
            risk_level=risk_level,
            confidence_score=confidence_score,
            analysis_timestamp=datetime.utcnow(),
            metadata={"agent_id": self.agent_id, "analysis_type": "rule_based"}
        )
    
    def _analyze_blood_test(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze blood test data"""
        # Placeholder blood test analysis
        return {
            "hemoglobin": {"value": data.get("hemoglobin", 14.0), "status": "normal"},
            "white_blood_cells": {"value": data.get("wbc", 7000), "status": "normal"},
            "platelets": {"value": data.get("platelets", 250000), "status": "normal"},
            "glucose": {"value": data.get("glucose", 90), "status": "normal"}
        }
    
    def _analyze_xray(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze X-ray data"""
        # Placeholder X-ray analysis
        return {
            "chest_clear": True,
            "lung_fields": "clear",
            "heart_size": "normal",
            "bone_structure": "intact"
        }
    
    def _analyze_mri(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze MRI data"""
        # Placeholder MRI analysis
        return {
            "brain_structure": "normal",
            "no_masses": True,
            "white_matter": "normal",
            "ventricular_system": "normal"
        }
    
    def _assess_blood_test_risk(self, findings: Dict[str, Any]) -> str:
        """Assess risk level for blood test results"""
        # Simple risk assessment logic
        abnormal_count = sum(1 for test in findings.values() if test.get("status") != "normal")
        if abnormal_count >= 3:
            return "high"
        elif abnormal_count >= 1:
            return "medium"
        else:
            return "low"
    
    def _assess_xray_risk(self, findings: Dict[str, Any]) -> str:
        """Assess risk level for X-ray results"""
        if not findings.get("chest_clear", True):
            return "high"
        return "low"
    
    def _assess_mri_risk(self, findings: Dict[str, Any]) -> str:
        """Assess risk level for MRI results"""
        if not findings.get("no_masses", True):
            return "high"
        return "low"
    
    async def _generate_recommendations(self, analysis_result: AnalysisResult) -> List[str]:
        """Generate recommendations based on analysis results"""
        # If we already have recommendations from AI analysis, use them
        if analysis_result.recommendations:
            return analysis_result.recommendations
        
        # Use Gemini to generate recommendations if available
        if self.gemini_service and self.gemini_service.client:
            try:
                ai_recommendations = await self.gemini_service.generate_recommendations(analysis_result.findings)
                if ai_recommendations:
                    return ai_recommendations
            except Exception as e:
                logger.warning(f"Failed to generate AI recommendations: {e}")
        
        # Fallback to rule-based recommendations
        recommendations = []
        
        if analysis_result.risk_level == "high":
            recommendations.append("Immediate follow-up with specialist recommended")
            recommendations.append("Consider additional diagnostic tests")
        elif analysis_result.risk_level == "medium":
            recommendations.append("Schedule follow-up appointment within 2 weeks")
            recommendations.append("Monitor symptoms closely")
        else:
            recommendations.append("Continue regular health monitoring")
            recommendations.append("Maintain current lifestyle and diet")
        
        # Add specific recommendations based on findings
        if analysis_result.report_type == "blood_test":
            recommendations.append("Continue regular blood work as scheduled")
        elif analysis_result.report_type == "xray":
            recommendations.append("Follow up on any respiratory symptoms")
        elif analysis_result.report_type == "mri":
            recommendations.append("Discuss results with neurologist if needed")
        
        return recommendations
    
    async def _save_analysis_result(self, analysis_result: AnalysisResult):
        """Save analysis result to database"""
        with get_session() as db:
            # Find the most recent medical report for this patient
            report = db.query(MedicalReport).filter(
                MedicalReport.patient_id == self.patient_id,
                MedicalReport.report_type == analysis_result.report_type
            ).order_by(MedicalReport.created_at.desc()).first()
            
            if report:
                # Update existing report with analysis results
                report.analysis_results = {
                    "findings": analysis_result.findings,
                    "risk_level": analysis_result.risk_level,
                    "confidence_score": analysis_result.confidence_score,
                    "recommendations": analysis_result.recommendations,
                    "analysis_timestamp": analysis_result.analysis_timestamp.isoformat(),
                    "agent_id": analysis_result.metadata.get("agent_id")
                }
                report.status = "completed"
                db.commit()
            else:
                logger.warning(f"No medical report found for patient {self.patient_id} with type {analysis_result.report_type}")
    
    async def _send_notification(self, notification_type: str, message: str, data: Dict[str, Any] = None):
        """Send notification to the planner"""
        if self.notification_callback:
            try:
                await self.notification_callback(
                    patient_id=self.patient_id,
                    notification_type=notification_type,
                    message=message,
                    data=data or {}
                )
            except Exception as e:
                logger.error(f"Failed to send notification: {e}")
        else:
            logger.warning("No notification callback set for agent")
    
    def set_notification_callback(self, callback: Callable):
        """Set the notification callback function"""
        self.notification_callback = callback
    
    async def is_healthy(self) -> bool:
        """Check if the agent is healthy"""
        try:
            # Check if agent is responsive
            time_since_activity = datetime.utcnow() - self.last_activity
            if time_since_activity > timedelta(minutes=30):
                return False
            
            # Check if processing task is still running
            if self.processing_task and not self.processing_task.done():
                return True
            
            # Check status
            return self.status in [AgentStatus.ACTIVE, AgentStatus.COMPLETED]
            
        except Exception as e:
            logger.error(f"Health check failed for agent {self.agent_id}: {e}")
            return False
    
    async def terminate(self):
        """Terminate the agent and clean up resources"""
        logger.info(f"Terminating PatientAgent {self.agent_id} for patient {self.patient_id}")
        
        self.status = AgentStatus.TERMINATED
        
        # Cancel processing task if running
        if self.processing_task and not self.processing_task.done():
            self.processing_task.cancel()
            try:
                await self.processing_task
            except asyncio.CancelledError:
                pass
        
        # Clear callback
        self.notification_callback = None
        
        logger.info(f"PatientAgent {self.agent_id} terminated successfully")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current agent status"""
        return {
            "agent_id": self.agent_id,
            "patient_id": self.patient_id,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "last_activity": self.last_activity.isoformat(),
            "analysis_results_count": len(self.analysis_results),
            "is_processing": self.processing_task is not None and not self.processing_task.done()
        }
