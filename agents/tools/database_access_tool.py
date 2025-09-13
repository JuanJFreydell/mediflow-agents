"""
Database Access Tool - Tool 4 of 4

This tool provides comprehensive database access for patient subagents.
Handles medical data storage, retrieval, and analysis with proper security and auditing.

PROMPT SYSTEM:
The tool uses structured queries and prompts for:
- Medical data standardization
- Clinical data validation
- Temporal data analysis
- Cohort identification
- Risk pattern detection
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Union
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, asc, func
import json
import uuid

from database import get_session, Patient, MedicalReport, AgentSession, Notification

logger = logging.getLogger(__name__)

class DatabaseAccessTool:
    """
    Comprehensive database access tool for patient medical data
    
    Features:
    - Patient data CRUD operations
    - Medical report management
    - Historical data analysis
    - Clinical data validation
    - Audit trail maintenance
    - Performance optimization
    - Security compliance
    """
    
    def __init__(self, patient_id: str):
        self.patient_id = patient_id
        self.status = "ready"
        self.query_history = []
        self.access_log = []
        
        # Data validation schemas
        self.validation_schemas = self._create_validation_schemas()
        self.standardization_prompts = self._create_standardization_prompts()
        
        logger.info(f"Database Access Tool initialized for patient {patient_id}")
    
    def _create_validation_schemas(self) -> Dict[str, Dict]:
        """
        Data validation schemas for different medical data types
        
        Ensures data integrity and clinical relevance
        """
        return {
            "blood_test": {
                "required_fields": ["hemoglobin", "wbc", "platelets"],
                "optional_fields": ["glucose", "cholesterol", "triglycerides"],
                "value_ranges": {
                    "hemoglobin": {"min": 5.0, "max": 20.0, "unit": "g/dL"},
                    "wbc": {"min": 1000, "max": 50000, "unit": "cells/μL"},
                    "platelets": {"min": 50000, "max": 1000000, "unit": "cells/μL"},
                    "glucose": {"min": 30, "max": 500, "unit": "mg/dL"}
                },
                "critical_values": {
                    "hemoglobin": {"critical_low": 6.0, "critical_high": 18.0},
                    "wbc": {"critical_low": 2000, "critical_high": 30000},
                    "platelets": {"critical_low": 100000, "critical_high": 800000}
                }
            },
            "vital_signs": {
                "required_fields": ["systolic_bp", "diastolic_bp", "heart_rate"],
                "optional_fields": ["temperature", "respiratory_rate", "oxygen_saturation"],
                "value_ranges": {
                    "systolic_bp": {"min": 60, "max": 250, "unit": "mmHg"},
                    "diastolic_bp": {"min": 30, "max": 150, "unit": "mmHg"},
                    "heart_rate": {"min": 30, "max": 200, "unit": "bpm"},
                    "temperature": {"min": 32.0, "max": 45.0, "unit": "°C"}
                },
                "critical_values": {
                    "systolic_bp": {"critical_low": 80, "critical_high": 200},
                    "heart_rate": {"critical_low": 40, "critical_high": 150}
                }
            },
            "hepatitis_test": {
                "required_fields": ["test_type"],
                "optional_fields": ["anti_hav", "hbsag", "anti_hbs", "anti_hcv"],
                "valid_values": {
                    "test_type": ["hepatitis_a", "hepatitis_b", "hepatitis_c", "comprehensive"],
                    "result_values": ["positive", "negative", "indeterminate"]
                }
            }
        }
    
    def _create_standardization_prompts(self) -> Dict[str, str]:
        """
        Data standardization prompts for consistent medical data storage
        """
        return {
            "lab_values": """
            LABORATORY VALUE STANDARDIZATION:
            
            Convert all laboratory values to standard units:
            - Hemoglobin: g/dL
            - White Blood Cells: cells/μL  
            - Platelets: cells/μL
            - Glucose: mg/dL
            - Cholesterol: mg/dL
            - Creatinine: mg/dL
            
            Flag critical values outside normal ranges:
            - Document reference ranges used
            - Note any conversion factors applied
            - Include laboratory source information
            - Timestamp all measurements
            """,
            
            "vital_signs": """
            VITAL SIGNS STANDARDIZATION:
            
            Standard units and formats:
            - Blood Pressure: mmHg (systolic/diastolic)
            - Heart Rate: beats per minute (bpm)
            - Temperature: Celsius (°C)
            - Respiratory Rate: breaths per minute
            - Oxygen Saturation: percentage (%)
            - Weight: kilograms (kg)
            - Height: centimeters (cm)
            
            Include measurement context:
            - Patient position (sitting, lying, standing)
            - Measurement method (manual, automatic)
            - Time of measurement
            - Any interfering factors
            """,
            
            "symptoms": """
            SYMPTOM DOCUMENTATION STANDARDIZATION:
            
            Use structured symptom reporting:
            - Symptom name (standardized terminology)
            - Severity scale (1-10 or mild/moderate/severe)
            - Duration (onset time, frequency)
            - Associated factors (triggers, relievers)
            - Impact on daily activities
            - Patient-reported vs. observed
            
            Link to relevant clinical codes:
            - ICD-10 codes when applicable
            - SNOMED CT codes for precision
            - Maintain patient's own description
            """
        }
    
    async def store_medical_data(self, medical_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Store new medical data in the database with validation
        
        Args:
            medical_data: Medical data to store
            
        Returns:
            Storage result with validation status
        """
        try:
            # Validate the medical data
            validation_result = await self._validate_medical_data(medical_data)
            
            if not validation_result["is_valid"]:
                logger.warning(f"Medical data validation failed for patient {self.patient_id}: {validation_result['errors']}")
                return {
                    "success": False,
                    "errors": validation_result["errors"],
                    "message": "Data validation failed"
                }
            
            # Standardize the data
            standardized_data = await self._standardize_medical_data(medical_data)
            
            # Create medical report record
            with get_session() as session:
                report = MedicalReport(
                    patient_id=self.patient_id,
                    report_type=medical_data.get("type", "general"),
                    report_data=standardized_data,
                    status="stored",
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                
                session.add(report)
                session.commit()
                
                report_id = report.id
            
            # Log the access
            await self._log_database_access("store", "medical_report", report_id)
            
            logger.info(f"Medical data stored for patient {self.patient_id}: {report_id}")
            
            return {
                "success": True,
                "report_id": report_id,
                "validation_result": validation_result,
                "standardized_data": standardized_data
            }
            
        except Exception as e:
            logger.error(f"Failed to store medical data for patient {self.patient_id}: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Database storage failed"
            }
    
    async def store_analysis_results(self, analysis_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Store AI analysis results in the database
        
        Args:
            analysis_data: Analysis results to store
            
        Returns:
            Storage result
        """
        try:
            with get_session() as session:
                # Find the most recent medical report for this patient
                latest_report = session.query(MedicalReport).filter(
                    MedicalReport.patient_id == self.patient_id
                ).order_by(desc(MedicalReport.created_at)).first()
                
                if latest_report:
                    # Update the report with analysis results
                    latest_report.analysis_results = analysis_data
                    latest_report.status = "analyzed"
                    latest_report.updated_at = datetime.utcnow()
                    
                    session.commit()
                    
                    # Log the access
                    await self._log_database_access("update", "analysis_results", latest_report.id)
                    
                    return {
                        "success": True,
                        "report_id": latest_report.id,
                        "message": "Analysis results stored successfully"
                    }
                else:
                    return {
                        "success": False,
                        "message": "No medical report found to update"
                    }
            
        except Exception as e:
            logger.error(f"Failed to store analysis results for patient {self.patient_id}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_patient_info(self) -> Dict[str, Any]:
        """
        Get comprehensive patient information
        用于Patient Agent的永久context数据获取
        
        Returns:
            Patient demographic and basic information (simplified format for agent use)
        """
        try:
            with get_session() as session:
                patient = session.query(Patient).filter(
                    Patient.id == self.patient_id
                ).first()
                
                if not patient:
                    logger.warning(f"Patient {self.patient_id} not found in database")
                    return {
                        "id": self.patient_id,
                        "name": "Unknown Patient",
                        "email": "unknown@example.com",
                        "contact_info": {}
                    }
                
                # 简化格式，直接返回患者信息（不包装在success字段中）
                patient_info = {
                    "id": patient.id,
                    "name": patient.name,
                    "date_of_birth": patient.date_of_birth.isoformat() if patient.date_of_birth else None,
                    "gender": patient.gender,
                    "contact_info": patient.contact_info or {},
                    "email": self._extract_email_from_contact(patient.contact_info),
                    "created_at": patient.created_at.isoformat(),
                    "updated_at": patient.updated_at.isoformat()
                }
                
                # Log the access
                await self._log_database_access("read", "patient_info", self.patient_id)
                
                return patient_info
            
        except Exception as e:
            logger.error(f"Failed to get patient info for {self.patient_id}: {e}")
            # 返回默认信息以保持系统稳定
            return {
                "id": self.patient_id,
                "name": "Unknown Patient",
                "email": "unknown@example.com",
                "contact_info": {},
                "error": str(e)
            }
    
    def _extract_email_from_contact(self, contact_info: Dict) -> str:
        """从联系信息中提取email地址"""
        if not contact_info:
            return "unknown@example.com"
        
        # 尝试不同的可能字段名
        email_fields = ['email', 'email_address', 'e_mail', 'mail']
        
        for field in email_fields:
            if field in contact_info and contact_info[field]:
                return contact_info[field]
        
        # 如果contact_info是字符串且包含@符号
        if isinstance(contact_info, str) and '@' in contact_info:
            return contact_info
        
        return "unknown@example.com"
    
    async def get_patient_medical_history(self, days_back: int = 365) -> List[Dict[str, Any]]:
        """
        Get patient medical history for specified time period
        
        Args:
            days_back: Number of days to look back
            
        Returns:
            List of medical reports and findings
        """
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days_back)
            
            with get_session() as session:
                reports = session.query(MedicalReport).filter(
                    and_(
                        MedicalReport.patient_id == self.patient_id,
                        MedicalReport.created_at >= cutoff_date
                    )
                ).order_by(desc(MedicalReport.created_at)).all()
                
                history = []
                for report in reports:
                    history.append({
                        "report_id": report.id,
                        "report_type": report.report_type,
                        "report_data": report.report_data,
                        "analysis_results": report.analysis_results,
                        "status": report.status,
                        "created_at": report.created_at.isoformat(),
                        "updated_at": report.updated_at.isoformat()
                    })
                
                # Log the access
                await self._log_database_access("read", "medical_history", f"{len(history)}_records")
                
                return history
            
        except Exception as e:
            logger.error(f"Failed to get medical history for patient {self.patient_id}: {e}")
            return []
    
    async def search_medical_records(
        self,
        search_criteria: Dict[str, Any],
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Search medical records based on criteria
        
        Args:
            search_criteria: Search parameters (type, date_range, findings, etc.)
            limit: Maximum number of records to return
            
        Returns:
            Matching medical records
        """
        try:
            with get_session() as session:
                query = session.query(MedicalReport).filter(
                    MedicalReport.patient_id == self.patient_id
                )
                
                # Apply search filters
                if "report_type" in search_criteria:
                    query = query.filter(
                        MedicalReport.report_type == search_criteria["report_type"]
                    )
                
                if "date_from" in search_criteria:
                    date_from = datetime.fromisoformat(search_criteria["date_from"])
                    query = query.filter(MedicalReport.created_at >= date_from)
                
                if "date_to" in search_criteria:
                    date_to = datetime.fromisoformat(search_criteria["date_to"])
                    query = query.filter(MedicalReport.created_at <= date_to)
                
                if "status" in search_criteria:
                    query = query.filter(MedicalReport.status == search_criteria["status"])
                
                # Execute query
                results = query.order_by(desc(MedicalReport.created_at)).limit(limit).all()
                
                records = []
                for record in results:
                    records.append({
                        "report_id": record.id,
                        "report_type": record.report_type,
                        "report_data": record.report_data,
                        "analysis_results": record.analysis_results,
                        "status": record.status,
                        "created_at": record.created_at.isoformat()
                    })
                
                # Log the access
                await self._log_database_access("search", "medical_records", f"{len(records)}_found")
                
                return records
            
        except Exception as e:
            logger.error(f"Failed to search medical records for patient {self.patient_id}: {e}")
            return []
    
    async def get_clinical_trends(self, parameter: str, days: int = 90) -> Dict[str, Any]:
        """
        Analyze clinical parameter trends over time
        
        Args:
            parameter: Clinical parameter to analyze (e.g., 'hemoglobin', 'blood_pressure')
            days: Number of days to analyze
            
        Returns:
            Trend analysis results
        """
        try:
            # Get relevant medical history
            history = await self.get_patient_medical_history(days)
            
            # Extract parameter values over time
            trend_data = []
            for record in history:
                report_data = record.get("report_data", {})
                
                # Look for parameter in different possible locations
                value = None
                if parameter in report_data:
                    value = report_data[parameter]
                elif "data" in report_data and parameter in report_data["data"]:
                    value = report_data["data"][parameter]
                
                if value is not None:
                    trend_data.append({
                        "date": record["created_at"],
                        "value": value,
                        "report_id": record["report_id"]
                    })
            
            # Perform trend analysis
            trend_analysis = await self._analyze_trends(trend_data, parameter)
            
            # Log the access
            await self._log_database_access("analyze", "clinical_trends", parameter)
            
            return {
                "success": True,
                "parameter": parameter,
                "data_points": len(trend_data),
                "trend_analysis": trend_analysis,
                "raw_data": trend_data
            }
            
        except Exception as e:
            logger.error(f"Failed to analyze trends for {parameter} in patient {self.patient_id}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def create_agent_session(self, session_data: Dict[str, Any]) -> str:
        """
        Create a new agent session record
        
        Args:
            session_data: Session information
            
        Returns:
            Session ID
        """
        try:
            with get_session() as session:
                agent_session = AgentSession(
                    patient_id=self.patient_id,
                    session_type=session_data.get("type", "patient_analysis"),
                    status="active",
                    created_at=datetime.utcnow(),
                    session_metadata=session_data
                )
                
                session.add(agent_session)
                session.commit()
                
                session_id = agent_session.id
            
            # Log the access
            await self._log_database_access("create", "agent_session", session_id)
            
            return session_id
            
        except Exception as e:
            logger.error(f"Failed to create agent session for patient {self.patient_id}: {e}")
            raise
    
    async def store_notification(self, notification_data: Dict[str, Any]) -> str:
        """
        Store notification record in database
        
        Args:
            notification_data: Notification information
            
        Returns:
            Notification ID
        """
        try:
            # First, find the active agent session
            with get_session() as session:
                agent_session = session.query(AgentSession).filter(
                    and_(
                        AgentSession.patient_id == self.patient_id,
                        AgentSession.status == "active"
                    )
                ).order_by(desc(AgentSession.created_at)).first()
                
                if not agent_session:
                    # Create a default session if none exists
                    agent_session = AgentSession(
                        patient_id=self.patient_id,
                        session_type="notification_session",
                        status="active",
                        created_at=datetime.utcnow()
                    )
                    session.add(agent_session)
                    session.flush()
                
                # Create notification record
                notification = Notification(
                    agent_session_id=agent_session.id,
                    notification_type=notification_data.get("type", "general"),
                    message=notification_data.get("message", ""),
                    data=notification_data.get("data", {}),
                    status="pending",
                    created_at=datetime.utcnow()
                )
                
                session.add(notification)
                session.commit()
                
                notification_id = notification.id
            
            # Log the access
            await self._log_database_access("create", "notification", notification_id)
            
            return notification_id
            
        except Exception as e:
            logger.error(f"Failed to store notification for patient {self.patient_id}: {e}")
            raise
    
    async def _validate_medical_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Validate medical data against schemas"""
        data_type = data.get("type", "unknown")
        validation_schema = self.validation_schemas.get(data_type)
        
        if not validation_schema:
            return {
                "is_valid": True,
                "warnings": [f"No validation schema for data type: {data_type}"]
            }
        
        errors = []
        warnings = []
        
        # Check required fields
        data_content = data.get("data", {})
        for required_field in validation_schema.get("required_fields", []):
            if required_field not in data_content:
                errors.append(f"Missing required field: {required_field}")
        
        # Check value ranges
        value_ranges = validation_schema.get("value_ranges", {})
        for field, value in data_content.items():
            if field in value_ranges:
                range_info = value_ranges[field]
                try:
                    numeric_value = float(value)
                    if numeric_value < range_info["min"] or numeric_value > range_info["max"]:
                        warnings.append(f"{field} value {value} outside normal range ({range_info['min']}-{range_info['max']} {range_info['unit']})")
                except (ValueError, TypeError):
                    errors.append(f"{field} should be numeric, got: {value}")
        
        # Check critical values
        critical_values = validation_schema.get("critical_values", {})
        for field, value in data_content.items():
            if field in critical_values:
                critical_info = critical_values[field]
                try:
                    numeric_value = float(value)
                    if numeric_value <= critical_info["critical_low"] or numeric_value >= critical_info["critical_high"]:
                        warnings.append(f"CRITICAL: {field} value {value} requires immediate attention")
                except (ValueError, TypeError):
                    pass
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "validation_schema": data_type
        }
    
    async def _standardize_medical_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Standardize medical data format"""
        standardized = {
            "original_data": data,
            "standardized_at": datetime.utcnow().isoformat(),
            "data_type": data.get("type", "unknown"),
            "source": data.get("source", "unknown"),
            "standardized_values": {}
        }
        
        # Apply standardization based on data type
        data_type = data.get("type", "unknown")
        data_content = data.get("data", {})
        
        if data_type == "blood_test":
            standardized["standardized_values"] = self._standardize_lab_values(data_content)
        elif data_type == "vital_signs":
            standardized["standardized_values"] = self._standardize_vital_signs(data_content)
        else:
            standardized["standardized_values"] = data_content
        
        return standardized
    
    def _standardize_lab_values(self, lab_data: Dict[str, Any]) -> Dict[str, Any]:
        """Standardize laboratory values to consistent units"""
        standardized = {}
        
        # Standard unit conversions
        conversions = {
            "hemoglobin": {"target_unit": "g/dL", "conversion_factor": 1.0},
            "wbc": {"target_unit": "cells/μL", "conversion_factor": 1.0},
            "platelets": {"target_unit": "cells/μL", "conversion_factor": 1.0},
            "glucose": {"target_unit": "mg/dL", "conversion_factor": 1.0}
        }
        
        for field, value in lab_data.items():
            if field.lower() in conversions:
                conversion_info = conversions[field.lower()]
                try:
                    numeric_value = float(value) * conversion_info["conversion_factor"]
                    standardized[field] = {
                        "value": numeric_value,
                        "unit": conversion_info["target_unit"],
                        "original_value": value
                    }
                except (ValueError, TypeError):
                    standardized[field] = {"value": value, "note": "non_numeric_value"}
            else:
                standardized[field] = {"value": value}
        
        return standardized
    
    def _standardize_vital_signs(self, vital_data: Dict[str, Any]) -> Dict[str, Any]:
        """Standardize vital signs to consistent units"""
        standardized = {}
        
        # Standard units for vital signs
        standard_units = {
            "systolic_bp": "mmHg",
            "diastolic_bp": "mmHg",
            "heart_rate": "bpm",
            "temperature": "°C",
            "respiratory_rate": "breaths/min",
            "oxygen_saturation": "%"
        }
        
        for field, value in vital_data.items():
            if field.lower() in standard_units:
                standardized[field] = {
                    "value": value,
                    "unit": standard_units[field.lower()],
                    "measurement_time": datetime.utcnow().isoformat()
                }
            else:
                standardized[field] = {"value": value}
        
        return standardized
    
    async def _analyze_trends(self, trend_data: List[Dict], parameter: str) -> Dict[str, Any]:
        """Analyze clinical parameter trends"""
        if len(trend_data) < 2:
            return {
                "trend": "insufficient_data",
                "message": "Need at least 2 data points for trend analysis"
            }
        
        # Sort by date
        sorted_data = sorted(trend_data, key=lambda x: x["date"])
        
        # Calculate trend
        values = [float(point["value"]) for point in sorted_data if isinstance(point["value"], (int, float))]
        
        if len(values) < 2:
            return {
                "trend": "insufficient_numeric_data",
                "message": "Need at least 2 numeric values for trend analysis"
            }
        
        # Simple trend analysis
        first_value = values[0]
        last_value = values[-1]
        change = last_value - first_value
        percent_change = (change / first_value) * 100 if first_value != 0 else 0
        
        # Determine trend direction
        if abs(percent_change) < 5:
            trend_direction = "stable"
        elif percent_change > 0:
            trend_direction = "increasing"
        else:
            trend_direction = "decreasing"
        
        return {
            "trend": trend_direction,
            "first_value": first_value,
            "last_value": last_value,
            "absolute_change": change,
            "percent_change": round(percent_change, 2),
            "data_points_analyzed": len(values),
            "time_span_days": (datetime.fromisoformat(sorted_data[-1]["date"]) - datetime.fromisoformat(sorted_data[0]["date"])).days
        }
    
    async def _log_database_access(self, operation: str, table: str, record_id: str):
        """Log database access for auditing"""
        access_log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "patient_id": self.patient_id,
            "operation": operation,
            "table": table,
            "record_id": record_id,
            "tool": "DatabaseAccessTool"
        }
        
        self.access_log.append(access_log_entry)
        
        # In production, this would also log to a secure audit system
        logger.info(f"Database access logged: {operation} on {table} for patient {self.patient_id}")
    
    def get_access_log(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent database access log"""
        return self.access_log[-limit:]
    
    def get_query_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent query history"""
        return self.query_history[-limit:]
    
    def get_status(self) -> Dict[str, Any]:
        """Get tool status information"""
        return {
            "tool": "DatabaseAccessTool",
            "status": self.status,
            "patient_id": self.patient_id,
            "total_queries": len(self.query_history),
            "access_log_entries": len(self.access_log),
            "capabilities": [
                "medical_data_storage",
                "patient_information_retrieval",
                "medical_history_analysis",
                "clinical_trend_analysis",
                "data_validation",
                "audit_logging",
                "search_functionality"
            ]
        }