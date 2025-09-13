"""
Diagnose Model API Tool - Tool 2 of 4

This tool interfaces with AI diagnostic models to analyze patient medical data.
Provides comprehensive medical analysis using advanced AI models with structured prompts.

PROMPT SYSTEM:
The tool uses sophisticated medical prompts for:
- Differential diagnosis generation
- Risk assessment and stratification  
- Treatment recommendations
- Follow-up care planning
- Clinical decision support
"""

import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional
import json
import uuid

from services.gemini_service import GeminiService
from prompts.diagnose_api_prompts import DIAGNOSTIC_ANALYSIS_PROMPT

logger = logging.getLogger(__name__)

class DiagnoseAPITool:
    """
    AI-powered diagnostic analysis tool
    
    Features:
    - Multi-modal medical data analysis
    - Differential diagnosis generation
    - Risk stratification
    - Treatment recommendations
    - Clinical decision support
    - Medical literature integration
    """
    
    def __init__(self, patient_id: str):
        self.patient_id = patient_id
        self.status = "ready"
        self.gemini_service = GeminiService()
        self.analysis_history = []
        
        # Diagnostic prompts
        self.diagnostic_prompt_template = self._create_diagnostic_prompt_template()
        self.risk_assessment_prompt = self._create_risk_assessment_prompt()
        self.treatment_prompt = self._create_treatment_prompt()
        
        logger.info(f"Diagnose API Tool initialized for patient {patient_id}")
    
    def _create_diagnostic_prompt_template(self) -> str:
        """
        Comprehensive diagnostic analysis prompt template
        
        Based on medical diagnostic reasoning frameworks and clinical guidelines
        """
        return """
        You are an expert medical AI assistant providing diagnostic analysis. 
        Analyze the patient data systematically and provide comprehensive medical insights.

        PATIENT DATA:
        {patient_data}

        CURRENT MEDICAL FINDINGS:
        {current_findings}

        MEDICAL HISTORY:
        {medical_history}

        CLINICAL ANALYSIS FRAMEWORK:

        1. CHIEF COMPLAINT ANALYSIS:
           - Primary presenting symptoms
           - Symptom timeline and progression
           - Associated symptoms
           - Severity assessment (1-10 scale)

        2. DIFFERENTIAL DIAGNOSIS:
           Generate top 5 most likely diagnoses based on:
           - Clinical presentation
           - Laboratory findings
           - Imaging results (if available)
           - Patient demographics and risk factors
           
           For each diagnosis, provide:
           - Probability estimate (%)
           - Supporting evidence
           - Contradicting evidence
           - Additional tests needed for confirmation

        3. RISK STRATIFICATION:
           - Immediate risk level (Low/Moderate/High/Critical)
           - Risk factors present
           - Protective factors
           - Urgency of intervention needed

        4. RED FLAGS ASSESSMENT:
           Identify any critical findings requiring immediate attention:
           - Life-threatening conditions
           - Time-sensitive diagnoses
           - Emergency department referral criteria

        5. TREATMENT RECOMMENDATIONS:
           - First-line treatment options
           - Contraindications to consider
           - Monitoring requirements
           - Expected treatment response timeline

        6. FOLLOW-UP PLAN:
           - Recommended follow-up interval
           - Specific monitoring parameters
           - When to escalate care
           - Patient education priorities

        7. PREVENTIVE MEASURES:
           - Risk factor modification
           - Screening recommendations
           - Lifestyle interventions
           - Vaccination needs

        PROVIDE STRUCTURED JSON RESPONSE:
        {
            "analysis_id": "unique_analysis_id",
            "timestamp": "ISO_datetime",
            "patient_id": "{patient_id}",
            "chief_complaint": {
                "primary_symptoms": [],
                "timeline": "description",
                "severity": "1-10",
                "associated_symptoms": []
            },
            "differential_diagnosis": [
                {
                    "diagnosis": "condition_name",
                    "probability": "percentage",
                    "icd10_code": "code",
                    "supporting_evidence": [],
                    "contradicting_evidence": [],
                    "additional_tests_needed": []
                }
            ],
            "risk_assessment": {
                "immediate_risk": "Low/Moderate/High/Critical",
                "risk_factors": [],
                "protective_factors": [],
                "urgency_level": "1-5"
            },
            "red_flags": {
                "present": true/false,
                "findings": [],
                "requires_immediate_attention": true/false
            },
            "treatment_recommendations": {
                "first_line": [],
                "alternatives": [],
                "contraindications": [],
                "monitoring": []
            },
            "follow_up": {
                "interval": "timeframe",
                "parameters_to_monitor": [],
                "escalation_criteria": [],
                "patient_education": []
            },
            "preventive_measures": {
                "risk_factor_modification": [],
                "screening_recommendations": [],
                "lifestyle_interventions": [],
                "vaccinations": []
            },
            "confidence_level": "percentage",
            "additional_notes": "clinical_insights"
        }

        IMPORTANT GUIDELINES:
        - Base recommendations on current medical evidence and guidelines
        - Consider patient-specific factors (age, comorbidities, medications)
        - Acknowledge limitations and uncertainty when appropriate
        - Prioritize patient safety in all recommendations
        - Use standardized medical terminology and ICD-10 codes
        - Provide clear, actionable recommendations
        """
    
    def _create_risk_assessment_prompt(self) -> str:
        """
        Specialized risk assessment prompt for detailed risk stratification
        """
        return """
        COMPREHENSIVE RISK ASSESSMENT ANALYSIS

        PATIENT PROFILE:
        {patient_profile}

        CLINICAL DATA:
        {clinical_data}

        RISK ASSESSMENT FRAMEWORK:

        1. CARDIOVASCULAR RISK:
           - Calculate ASCVD risk score if applicable
           - Framingham risk assessment
           - Risk factors: hypertension, diabetes, smoking, family history
           - Current medications affecting CV risk

        2. DIABETES RISK:
           - HbA1c levels and trends
           - Fasting glucose patterns
           - Risk factors: obesity, family history, ethnicity
           - Metabolic syndrome components

        3. INFECTION RISK:
           - Immunocompromised status
           - Recent exposures
           - Vaccination status
           - Current infection markers

        4. BLEEDING RISK:
           - Anticoagulation therapy
           - Platelet count and function
           - History of bleeding
           - Surgical/procedural considerations

        5. FALLS RISK:
           - Age-related factors
           - Medications affecting balance
           - Cognitive status
           - Environmental factors

        6. MEDICATION INTERACTIONS:
           - Current medication list
           - New prescription interactions
           - Renal/hepatic dosing considerations
           - Therapeutic drug monitoring needs

        PROVIDE RISK SCORE AND RECOMMENDATIONS FOR EACH CATEGORY:
        {
            "cardiovascular_risk": {
                "score": "percentage_10_year_risk",
                "category": "Low/Moderate/High",
                "recommendations": []
            },
            "diabetes_risk": {
                "score": "risk_level",
                "recommendations": []
            },
            "infection_risk": {
                "level": "Low/Moderate/High",
                "precautions": []
            },
            "bleeding_risk": {
                "score": "risk_level",
                "precautions": []
            },
            "falls_risk": {
                "score": "risk_level",
                "interventions": []
            },
            "medication_safety": {
                "interactions": [],
                "monitoring_needed": []
            }
        }
        """
    
    def _create_treatment_prompt(self) -> str:
        """
        Treatment planning and recommendation prompt
        """
        return """
        EVIDENCE-BASED TREATMENT PLANNING

        DIAGNOSIS:
        {primary_diagnosis}

        PATIENT FACTORS:
        {patient_factors}

        TREATMENT PLANNING FRAMEWORK:

        1. TREATMENT GOALS:
           - Primary objectives
           - Secondary objectives
           - Patient-centered outcomes
           - Quality of life considerations

        2. PHARMACOLOGICAL TREATMENT:
           - First-line medications with dosing
           - Second-line alternatives
           - Contraindications and cautions
           - Drug interactions
           - Monitoring parameters
           - Expected response timeline

        3. NON-PHARMACOLOGICAL INTERVENTIONS:
           - Lifestyle modifications
           - Physical therapy/rehabilitation
           - Dietary recommendations
           - Behavioral interventions
           - Complementary therapies

        4. MONITORING PLAN:
           - Clinical parameters to track
           - Laboratory monitoring schedule
           - Imaging follow-up if needed
           - Symptom tracking methods

        5. PATIENT EDUCATION:
           - Key educational points
           - Warning signs to watch for
           - When to seek medical attention
           - Self-management strategies

        6. PROGNOSIS:
           - Expected outcomes with treatment
           - Timeline for improvement
           - Long-term outlook
           - Factors affecting prognosis

        PROVIDE STRUCTURED TREATMENT PLAN:
        {
            "treatment_goals": {
                "primary": [],
                "secondary": [],
                "patient_centered": []
            },
            "pharmacological": {
                "first_line": [
                    {
                        "medication": "name",
                        "dose": "dosing_regimen",
                        "duration": "treatment_duration",
                        "monitoring": []
                    }
                ],
                "alternatives": [],
                "contraindications": []
            },
            "non_pharmacological": {
                "lifestyle": [],
                "therapy": [],
                "diet": [],
                "behavioral": []
            },
            "monitoring": {
                "clinical": [],
                "laboratory": [],
                "imaging": [],
                "frequency": "schedule"
            },
            "patient_education": {
                "key_points": [],
                "warning_signs": [],
                "self_management": []
            },
            "prognosis": {
                "expected_outcomes": [],
                "timeline": "improvement_timeline",
                "long_term_outlook": "description"
            }
        }
        """
    
    async def analyze_patient_data(self, combined_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        用户指定的诊断工具输入输出格式
        
        输入: {medical_history}{patient_data}
        输出: [your conclusion] 或 <need further help> 或 <need further test>
        
        Args:
            combined_data: Dictionary containing:
                - medical_history: List of patient's medical history
                - patient_data: Dict of current patient data
                - current_findings: Dict of current medical findings
            
        Returns:
            String output in specified format
        """
        try:
            analysis_id = str(uuid.uuid4())
            
            # 提取输入数据
            medical_history = combined_data.get("medical_history", [])
            patient_data = combined_data.get("patient_data", {})
            current_findings = combined_data.get("current_findings", {})
            
            # 创建决策分析prompt
            decision_prompt = f"""
            您是一位专业的医疗AI诊断助手。根据提供的患者数据进行诊断分析。

            医疗历史: {json.dumps(medical_history, indent=2)}
            患者数据: {json.dumps(patient_data, indent=2)}
            当前检查发现: {json.dumps(current_findings, indent=2)}

            请根据以下决策框架进行分析:

            1. 分析当前症状和检查结果
            2. 结合患者病史和风险因素
            3. 评估紧急程度和复杂性

            决策输出规则:
            - 如果能够给出明确的临床结论 -> 输出: [您的临床结论和建议]
            - 如果需要紧急医疗救助或专科会诊 -> 输出: <need further help>
            - 如果需要额外的检查来确认诊断 -> 输出: <need further test>

            请严格按照上述格式输出，不要包含其他格式或解释。
            """
            
            # 调用AI分析
            logger.info(f"开始诊断分析，患者 {self.patient_id}")
            
            analysis_result = await self.gemini_service.analyze_medical_data(
                data_type="diagnostic_decision",
                data=combined_data,
                custom_prompt=decision_prompt
            )
            
            # 处理AI响应并格式化为指定输出
            clinical_decision = self._format_clinical_decision(analysis_result, combined_data)
            
            # 存储分析历史
            self.analysis_history.append({
                "analysis_id": analysis_id,
                "timestamp": datetime.utcnow().isoformat(),
                "input_data": combined_data,
                "clinical_decision": clinical_decision
            })
            
            logger.info(f"诊断分析完成，患者 {self.patient_id}: {clinical_decision[:50]}...")
            
            return {
                "success": True,
                "analysis_result": clinical_decision,
                "timestamp": datetime.utcnow().isoformat(),
                "analysis_id": analysis_id
            }
            
        except Exception as e:
            logger.error(f"诊断分析失败，患者 {self.patient_id}: {e}")
            return {
                "success": False,
                "analysis_result": "<need further help>",
                "error": str(e),
                "message": "Diagnostic analysis failed - requiring manual review"
            }
    
    async def assess_risk_factors(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Specialized risk factor assessment
        
        Args:
            patient_data: Patient clinical data
            
        Returns:
            Detailed risk assessment across multiple domains
        """
        try:
            patient_profile = await self._get_patient_profile()
            
            prompt = self.risk_assessment_prompt.format(
                patient_profile=json.dumps(patient_profile, indent=2),
                clinical_data=json.dumps(patient_data, indent=2)
            )
            
            risk_analysis = await self.gemini_service.analyze_medical_data(
                data_type="risk_assessment",
                data=patient_data,
                custom_prompt=prompt
            )
            
            return {
                "success": True,
                "patient_id": self.patient_id,
                "risk_assessment": risk_analysis,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Risk assessment failed for patient {self.patient_id}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def generate_treatment_plan(
        self, 
        diagnosis: str, 
        patient_factors: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Generate evidence-based treatment plan
        
        Args:
            diagnosis: Primary diagnosis
            patient_factors: Patient-specific factors affecting treatment
            
        Returns:
            Comprehensive treatment plan
        """
        try:
            prompt = self.treatment_prompt.format(
                primary_diagnosis=diagnosis,
                patient_factors=json.dumps(patient_factors, indent=2)
            )
            
            treatment_plan = await self.gemini_service.analyze_medical_data(
                data_type="treatment_planning",
                data={"diagnosis": diagnosis, "patient_factors": patient_factors},
                custom_prompt=prompt
            )
            
            return {
                "success": True,
                "patient_id": self.patient_id,
                "diagnosis": diagnosis,
                "treatment_plan": treatment_plan,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Treatment planning failed for patient {self.patient_id}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def _get_patient_history(self) -> List[Dict[str, Any]]:
        """Get patient medical history from database"""
        # This would integrate with the database tool
        # For now, return mock data structure
        return [
            {
                "date": "2024-01-15",
                "type": "visit",
                "diagnosis": "Annual checkup",
                "findings": "Normal examination"
            }
        ]
    
    async def _get_patient_profile(self) -> Dict[str, Any]:
        """Get patient demographic and basic profile information"""
        # This would integrate with the database tool
        # For now, return mock data structure
        return {
            "age": 45,
            "gender": "M",
            "weight": "75kg",
            "height": "175cm",
            "allergies": [],
            "current_medications": [],
            "medical_conditions": []
        }
    
    def _format_medical_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Format and standardize medical data for analysis"""
        formatted = {
            "data_type": data.get("type", "unknown"),
            "timestamp": data.get("timestamp", datetime.utcnow().isoformat()),
            "findings": data.get("data", {}),
            "source": data.get("source", "clinical_input")
        }
        
        # Add structured formatting based on data type
        if formatted["data_type"] == "blood_test":
            formatted["lab_values"] = self._standardize_lab_values(data.get("data", {}))
        elif formatted["data_type"] == "vital_signs":
            formatted["vitals"] = self._standardize_vitals(data.get("data", {}))
        
        return formatted
    
    def _standardize_lab_values(self, lab_data: Dict[str, Any]) -> Dict[str, Any]:
        """Standardize laboratory values with reference ranges"""
        standardized = {}
        
        # Define reference ranges
        reference_ranges = {
            "hemoglobin": {"min": 13.5, "max": 17.5, "unit": "g/dL"},
            "wbc": {"min": 4500, "max": 11000, "unit": "cells/μL"},
            "platelets": {"min": 150000, "max": 450000, "unit": "cells/μL"},
            "glucose": {"min": 70, "max": 100, "unit": "mg/dL"},
            "ALT": {"min": 7, "max": 40, "unit": "U/L"},
            "AST": {"min": 10, "max": 40, "unit": "U/L"}
        }
        
        for test, value in lab_data.items():
            if test.lower() in reference_ranges:
                ref_range = reference_ranges[test.lower()]
                standardized[test] = {
                    "value": value,
                    "unit": ref_range["unit"],
                    "reference_range": f"{ref_range['min']}-{ref_range['max']}",
                    "abnormal": value < ref_range["min"] or value > ref_range["max"]
                }
            else:
                standardized[test] = {"value": value}
        
        return standardized
    
    def _standardize_vitals(self, vital_data: Dict[str, Any]) -> Dict[str, Any]:
        """Standardize vital signs with normal ranges"""
        standardized = {}
        
        # Define normal ranges
        normal_ranges = {
            "blood_pressure_systolic": {"min": 90, "max": 120, "unit": "mmHg"},
            "blood_pressure_diastolic": {"min": 60, "max": 80, "unit": "mmHg"},
            "heart_rate": {"min": 60, "max": 100, "unit": "bpm"},
            "temperature": {"min": 36.1, "max": 37.2, "unit": "°C"},
            "respiratory_rate": {"min": 12, "max": 20, "unit": "breaths/min"}
        }
        
        for vital, value in vital_data.items():
            if vital.lower() in normal_ranges:
                normal_range = normal_ranges[vital.lower()]
                standardized[vital] = {
                    "value": value,
                    "unit": normal_range["unit"],
                    "normal_range": f"{normal_range['min']}-{normal_range['max']}",
                    "abnormal": value < normal_range["min"] or value > normal_range["max"]
                }
            else:
                standardized[vital] = {"value": value}
        
        return standardized
    
    async def _process_analysis_result(
        self, 
        raw_result: Dict[str, Any], 
        analysis_id: str,
        input_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process and structure the AI analysis result"""
        
        processed_result = {
            "analysis_id": analysis_id,
            "patient_id": self.patient_id,
            "timestamp": datetime.utcnow().isoformat(),
            "input_data_summary": {
                "type": input_data.get("type"),
                "source": input_data.get("source", "unknown")
            },
            "analysis_result": raw_result,
            "confidence_score": raw_result.get("confidence_level", "Unknown"),
            "requires_review": self._requires_human_review(raw_result),
            "next_steps": self._generate_next_steps(raw_result)
        }
        
        return processed_result
    
    def _requires_human_review(self, analysis_result: Dict[str, Any]) -> bool:
        """Determine if analysis requires human physician review"""
        # Check for high-risk conditions
        risk_assessment = analysis_result.get("risk_assessment", {})
        red_flags = analysis_result.get("red_flags", {})
        
        return (
            risk_assessment.get("immediate_risk") in ["High", "Critical"] or
            red_flags.get("requires_immediate_attention", False) or
            analysis_result.get("confidence_level", "0%").replace("%", "") < "70"
        )
    
    def _generate_next_steps(self, analysis_result: Dict[str, Any]) -> List[str]:
        """Generate actionable next steps based on analysis"""
        next_steps = []
        
        # Add follow-up recommendations
        follow_up = analysis_result.get("follow_up", {})
        if follow_up.get("interval"):
            next_steps.append(f"Schedule follow-up in {follow_up['interval']}")
        
        # Add additional testing if needed
        for diagnosis in analysis_result.get("differential_diagnosis", []):
            if diagnosis.get("additional_tests_needed"):
                next_steps.extend(diagnosis["additional_tests_needed"])
        
        # Add treatment initiation if recommended
        treatment = analysis_result.get("treatment_recommendations", {})
        if treatment.get("first_line"):
            next_steps.append("Initiate recommended first-line treatment")
        
        return list(set(next_steps))  # Remove duplicates
    
    def _format_clinical_decision(self, analysis_result: Dict[str, Any], input_data: Dict[str, Any]) -> str:
        """
        格式化AI分析结果为用户指定的输出格式
        
        输出格式:
        - [your conclusion] 
        - <need further help>
        - <need further test>
        """
        try:
            # 提取AI分析结果
            if not analysis_result.get("success", False):
                return "<need further help>"
            
            ai_response = analysis_result.get("analysis", {})
            if isinstance(ai_response, str):
                response_text = ai_response
            else:
                response_text = str(ai_response)
            
            # 检查AI响应中的关键词和决策指标
            response_lower = response_text.lower()
            
            # 检查是否需要进一步帮助的关键词
            urgent_keywords = [
                "emergency", "urgent", "immediate", "critical", "life-threatening",
                "call 911", "go to emergency", "specialist", "hospitalization",
                "紧急", "急诊", "立即", "危重", "生命危险", "住院", "专科"
            ]
            
            # 检查是否需要进一步检查的关键词
            test_keywords = [
                "additional test", "further testing", "need test", "recommend test",
                "laboratory", "imaging", "biopsy", "blood work",
                "需要检查", "进一步检测", "额外检查", "建议检查", "化验", "影像学"
            ]
            
            # 决策逻辑
            if any(keyword in response_lower for keyword in urgent_keywords):
                return "<need further help>"
            elif any(keyword in response_lower for keyword in test_keywords):
                return "<need further test>"
            else:
                # 提取临床结论
                conclusion = self._extract_clinical_conclusion(ai_response, input_data)
                return f"[{conclusion}]"
                
        except Exception as e:
            logger.error(f"格式化临床决策失败: {e}")
            return "<need further help>"
    
    def _extract_clinical_conclusion(self, ai_response: Any, input_data: Dict[str, Any]) -> str:
        """提取并格式化临床结论"""
        try:
            if isinstance(ai_response, dict):
                # 尝试从结构化响应中提取结论
                conclusion_fields = [
                    "clinical_impression", "diagnosis", "summary", 
                    "conclusion", "recommendation", "assessment"
                ]
                
                for field in conclusion_fields:
                    if field in ai_response and ai_response[field]:
                        return str(ai_response[field])
                
                # 如果没有找到结构化字段，使用整个响应
                return str(ai_response)
            else:
                response_text = str(ai_response)
                
                # 清理和截取响应
                if len(response_text) > 200:
                    response_text = response_text[:200] + "..."
                
                return response_text
                
        except Exception as e:
            logger.error(f"提取临床结论失败: {e}")
            return "基于当前数据的临床分析已完成，建议根据检查结果进行相应治疗和随访"
    
    def get_analysis_history(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent analysis history for this patient"""
        return self.analysis_history[-limit:]
    
    def get_status(self) -> Dict[str, Any]:
        """Get tool status information"""
        return {
            "tool": "DiagnoseAPITool",
            "status": self.status,
            "patient_id": self.patient_id,
            "analyses_performed": len(self.analysis_history),
            "ai_service_status": self.gemini_service.get_status() if hasattr(self.gemini_service, 'get_status') else "Unknown",
            "capabilities": [
                "differential_diagnosis",
                "risk_assessment",
                "treatment_planning",
                "clinical_decision_support",
                "medical_literature_integration"
            ]
        }