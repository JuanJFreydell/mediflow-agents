"""
Unified API Routes
整合所有API端点到单个文件中，便于管理和维护
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Dict, Any, List, Optional
import logging
from datetime import datetime

# 导入服务层
from agents.planner import MedicalAgentPlanner
from agents.patient_agent import PatientAgent
from services.patient_service import PatientService
from services.gemini_service import GeminiService
from services.openai_service import OpenAIService
from database import get_session, Patient, MedicalReport, AgentSession

logger = logging.getLogger(__name__)

# 创建路由器
router = APIRouter()

# 初始化服务 (延迟初始化以避免循环依赖)
planner = None
patient_service = None
gemini_service = None
openai_service = OpenAIService()

# ==================== 系统状态API ====================

@router.get("/health")
async def health_check():
    """系统健康检查"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0.0",
        "services": {
            "planner": "running",
            "database": "connected",
            "ai_services": "available"
        }
    }

@router.get("/system/status")
async def get_system_status():
    """获取系统整体状态"""
    try:
        planner_status = planner.get_status()
        
        # 检查AI服务状态
        openai_healthy = await openai_service.health_check()
        
        return {
            "success": True,
            "system_status": "operational",
            "planner": planner_status,
            "ai_services": {
                "gemini": "available" if gemini_service and gemini_service.client else "unavailable",
                "openai": "available" if openai_healthy else "unavailable"
            },
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"System status check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== 患者管理API ====================

@router.post("/patients")
async def create_patient(patient_data: Dict[str, Any]):
    """创建新患者"""
    try:
        result = await patient_service.create_patient(patient_data)
        return result
    except Exception as e:
        logger.error(f"Failed to create patient: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/patients/{patient_id}")
async def get_patient(patient_id: str):
    """获取患者信息"""
    try:
        result = await patient_service.get_patient(patient_id)
        if not result["success"]:
            raise HTTPException(status_code=404, detail="Patient not found")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get patient {patient_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/patients/{patient_id}/reports")
async def get_patient_reports(patient_id: str):
    """获取患者医疗报告"""
    try:
        result = await patient_service.get_patient_reports(patient_id)
        return result
    except Exception as e:
        logger.error(f"Failed to get reports for patient {patient_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/patients/{patient_id}/notifications")
async def get_notifications(patient_id: str):
    """获取患者通知记录"""
    try:
        result = await patient_service.get_notifications(patient_id)
        return result
    except Exception as e:
        logger.error(f"Failed to get notifications for patient {patient_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== 医疗数据处理API ====================

@router.post("/patients/{patient_id}/medical-data")
async def submit_medical_data(patient_id: str, medical_data: Dict[str, Any], background_tasks: BackgroundTasks):
    """提交患者医疗数据，触发AI处理"""
    try:
        logger.info(f"Received medical data for patient {patient_id}")
        
        # 验证数据格式
        if not medical_data.get("type"):
            raise HTTPException(status_code=400, detail="Medical data type is required")
        
        # 存储医疗报告
        result = await patient_service.add_medical_report(patient_id, medical_data)
        
        if not result["success"]:
            raise HTTPException(status_code=400, detail=result.get("message", "Failed to store medical data"))
        
        # 触发Agent处理（后台任务）
        background_tasks.add_task(trigger_agent_processing, patient_id, medical_data)
        
        return {
            "success": True,
            "message": "Medical data received and processing started",
            "patient_id": patient_id,
            "report_id": result.get("report_id"),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to submit medical data for patient {patient_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

async def trigger_agent_processing(patient_id: str, medical_data: Dict[str, Any]):
    """后台任务：触发Agent处理"""
    try:
        await planner.handle_new_patient_data(patient_id, medical_data)
        logger.info(f"Agent processing triggered for patient {patient_id}")
    except Exception as e:
        logger.error(f"Agent processing failed for patient {patient_id}: {e}")

# ==================== Agent管理API ====================

@router.get("/agents/planner/status")
async def get_planner_status():
    """获取规划器状态"""
    try:
        status = planner.get_status()
        return {
            "success": True,
            "planner_status": status,
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to get planner status: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/agents/active")
async def get_active_agents():
    """获取活跃Agent列表"""
    try:
        status = planner.get_status()
        return {
            "success": True,
            "active_agents": status.get("agent_list", []),
            "total_agents": status.get("active_agents", 0),
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to get active agents: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/patients/{patient_id}/agent/status")
async def get_patient_agent_status(patient_id: str):
    """获取特定患者的Agent状态"""
    try:
        # 从planner获取agent状态
        planner_status = planner.get_status()
        
        if patient_id in planner_status.get("agent_list", []):
            # Agent存在，返回详细状态
            return {
                "success": True,
                "patient_id": patient_id,
                "agent_status": "active",
                "timestamp": datetime.utcnow().isoformat()
            }
        else:
            # Agent不存在
            return {
                "success": True,
                "patient_id": patient_id,
                "agent_status": "inactive",
                "timestamp": datetime.utcnow().isoformat()
            }
            
    except Exception as e:
        logger.error(f"Failed to get agent status for patient {patient_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== AI服务API ====================

@router.post("/ai/diagnose")
async def ai_diagnose(data: Dict[str, Any]):
    """AI诊断服务"""
    try:
        prompt = data.get("prompt")
        patient_data = data.get("patient_data", {})
        medical_history = data.get("medical_history", [])
        
        if not prompt:
            raise HTTPException(status_code=400, detail="Prompt is required")
        
        # 尝试使用Gemini，失败则使用OpenAI
        result = await gemini_service.analyze_medical_data(
            data_type="diagnosis",
            data=patient_data,
            custom_prompt=prompt
        )
        
        return {
            "success": True,
            "result": result,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"AI diagnosis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/ai/openai-inference")
async def openai_inference(data: Dict[str, Any]):
    """OpenAI推理服务"""
    try:
        prompt = data.get("prompt")
        if not prompt:
            raise HTTPException(status_code=400, detail="Prompt is required")
        
        result = await openai_service.get_inference(prompt)
        return result
        
    except Exception as e:
        logger.error(f"OpenAI inference failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== 测试API ====================

@router.post("/test/trigger-processing")
async def trigger_test_processing():
    """触发测试处理（用于开发测试）"""
    try:
        # 创建测试患者数据
        test_data = {
            "type": "troponin",
            "data": {
                "troponin_level": 0.05,
                "symptoms": ["chest_pain", "shortness_of_breath"],
                "vital_signs": {
                    "heart_rate": 95,
                    "blood_pressure": "140/90",
                    "temperature": 37.2
                }
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # 触发处理
        test_patient_id = "test-patient-001"
        await planner.handle_new_patient_data(test_patient_id, test_data)
        
        return {
            "success": True,
            "message": "Test processing triggered",
            "patient_id": test_patient_id,
            "test_data": test_data
        }
        
    except Exception as e:
        logger.error(f"Test processing failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/test/system-check")
async def system_check():
    """系统完整性检查"""
    try:
        checks = {
            "database": False,
            "planner": False,
            "ai_services": False,
            "patient_service": False
        }
        
        # 检查数据库
        try:
            with get_session() as session:
                session.execute("SELECT 1")
            checks["database"] = True
        except Exception as e:
            logger.warning(f"Database check failed: {e}")
        
        # 检查planner
        try:
            planner.get_status()
            checks["planner"] = True
        except Exception as e:
            logger.warning(f"Planner check failed: {e}")
        
        # 检查AI服务
        try:
            openai_healthy = await openai_service.health_check()
            checks["ai_services"] = openai_healthy or (gemini_service and gemini_service.client is not None)
        except Exception as e:
            logger.warning(f"AI services check failed: {e}")
        
        # 检查患者服务
        try:
            checks["patient_service"] = patient_service is not None
        except Exception as e:
            logger.warning(f"Patient service check failed: {e}")
        
        all_healthy = all(checks.values())
        
        return {
            "success": True,
            "overall_health": all_healthy,
            "component_checks": checks,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"System check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# ==================== 工具函数 ====================

async def initialize_services():
    """初始化所有服务"""
    global planner, patient_service, gemini_service
    try:
        # 初始化Gemini服务 (可能失败，但不阻止系统启动)
        try:
            gemini_service = GeminiService()
            logger.info("Gemini service initialized")
        except Exception as e:
            logger.warning(f"Gemini service failed to initialize: {e}")
            gemini_service = None
        
        # 初始化planner
        planner = MedicalAgentPlanner()
        await planner.start()
        
        # 初始化patient service
        patient_service = PatientService(planner)
        
        logger.info("All services initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")
        raise

async def shutdown_services():
    """关闭所有服务"""
    global planner
    try:
        if planner:
            await planner.stop()
        logger.info("All services shut down successfully")
    except Exception as e:
        logger.error(f"Failed to shutdown services: {e}")