"""
Test Request Tools - Tool 1 of 4

This tool handles requesting additional medical tests for patients.
Supports 5 critical medical tests with proper medical protocols.

PROMPT SYSTEM:
The tool uses structured prompts to determine appropriate tests based on:
- Patient medical history
- Current symptoms and findings  
- Clinical guidelines and protocols
- Risk factor assessments

Supported Tests:
1. Troponin (heart damage check)
2. D-dimer (blood clot screen)
3. Lactate (body stress/oxygen debt signal)
4. Blood cultures (find bacteria in bloodstream)
5. Respiratory PCR panel (COVID/Flu/RSV, etc.)
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import uuid
from prompts.test_request_prompts import (
    TROPONIN_TEST_PROMPT, D_DIMER_TEST_PROMPT, LACTATE_TEST_PROMPT,
    BLOOD_CULTURE_TEST_PROMPT, RESPIRATORY_PCR_TEST_PROMPT,
    TEST_COLLECTION_INSTRUCTIONS, TEST_INTERPRETATION_GUIDELINES
)

logger = logging.getLogger(__name__)

class TestRequestTools:
    """
    Tool for requesting critical medical tests
    
    Features:
    - Intelligent test recommendation based on patient data
    - Integration with medical laboratory systems
    - Test result tracking and follow-up
    - Clinical protocol compliance
    
    Supported Tests:
    1. Troponin (heart damage check)
    2. D-dimer (blood clot screen) 
    3. Lactate (body stress/oxygen debt signal)
    4. Blood cultures (find bacteria in bloodstream)
    5. Respiratory PCR panel (COVID/Flu/RSV, etc.)
    """
    
    def __init__(self, patient_id: str):
        self.patient_id = patient_id
        self.status = "ready"
        self.pending_requests = {}
        self.completed_tests = []
        
        # Clinical decision prompts
        self.troponin_test_prompt = self._create_troponin_test_prompt()
        self.d_dimer_test_prompt = self._create_d_dimer_test_prompt()
        self.lactate_test_prompt = self._create_lactate_test_prompt()
        self.blood_culture_test_prompt = self._create_blood_culture_test_prompt()
        self.respiratory_pcr_test_prompt = self._create_respiratory_pcr_test_prompt()
        
        logger.info(f"Test Request Tools initialized for patient {patient_id}")
    
    def _create_troponin_test_prompt(self) -> str:
        """
        Clinical decision prompt for troponin testing (heart damage check)
        """
        return """
        TROPONIN TEST DECISION PROTOCOL:
        
        REQUEST TROPONIN TESTING IF ANY OF THE FOLLOWING:
        
        1. CHEST PAIN PRESENTATIONS:
           - Acute chest pain of any duration
           - Chest discomfort with radiation to arm, jaw, or back
           - Chest pressure or tightness
           - Substernal chest pain
        
        2. ACUTE CORONARY SYNDROME SYMPTOMS:
           - Shortness of breath with chest symptoms
           - Nausea/vomiting with chest pain
           - Diaphoresis (sweating) with chest symptoms
           - Lightheadedness with chest pain
        
        3. HIGH-RISK PATIENTS WITH SYMPTOMS:
           - Known coronary artery disease
           - Previous myocardial infarction
           - Diabetes with chest symptoms
           - Hypertension with acute chest pain
           - Family history of early CAD
        
        4. POST-PROCEDURAL MONITORING:
           - After cardiac catheterization
           - Post-cardiac surgery
           - After electrical cardioversion
        
        5. OTHER INDICATIONS:
           - Unexplained shortness of breath
           - Syncope with cardiac risk factors
           - Suspected heart failure exacerbation
           - Drug overdose affecting heart
        
        TEST SPECIFICATIONS:
        - Order: Troponin I or Troponin T
        - Timing: Immediate, repeat in 6 hours if negative
        - Critical value: >0.04 ng/mL (varies by assay)
        - Urgency: STAT for acute presentations
        """
    
    def _create_d_dimer_test_prompt(self) -> str:
        """
        Clinical decision prompt for D-dimer testing (blood clot screen)
        """
        return """
        D-DIMER TEST DECISION PROTOCOL:
        
        REQUEST D-DIMER TESTING IF ANY OF THE FOLLOWING:
        
        1. PULMONARY EMBOLISM SUSPICION:
           - Acute shortness of breath
           - Pleuritic chest pain
           - Hemoptysis (coughing blood)
           - Tachycardia with respiratory symptoms
        
        2. DEEP VEIN THROMBOSIS SUSPICION:
           - Unilateral leg swelling
           - Leg pain with swelling
           - Warmth and redness in leg
           - Palpable cord in leg
        
        3. RISK FACTORS FOR CLOTTING:
           - Recent surgery (within 4 weeks)
           - Prolonged immobilization
           - Active cancer
           - Pregnancy or postpartum
           - Oral contraceptive use
           - Known thrombophilia
        
        4. CLINICAL SCORING (Wells Score):
           - Use Wells PE score for pulmonary embolism
           - Use Wells DVT score for deep vein thrombosis
           - D-dimer appropriate for low-moderate risk
        
        5. CONTRAINDICATIONS:
           - High clinical probability (proceed to imaging)
           - Recent trauma or surgery (may be elevated)
           - Active infection (may be falsely elevated)
        
        TEST SPECIFICATIONS:
        - Normal value: <500 ng/mL FEU
        - High sensitivity but low specificity
        - Negative result helps rule out VTE
        - Positive result requires further imaging
        """
    
    def _create_lactate_test_prompt(self) -> str:
        """
        Clinical decision prompt for lactate testing (body stress/oxygen debt signal)
        """
        return """
        LACTATE TEST DECISION PROTOCOL:
        
        REQUEST LACTATE TESTING IF ANY OF THE FOLLOWING:
        
        1. SEPSIS/SHOCK EVALUATION:
           - Suspected sepsis with organ dysfunction
           - Hypotension requiring vasopressors
           - Signs of tissue hypoperfusion
           - Altered mental status with infection
        
        2. ACUTE ILLNESS PRESENTATIONS:
           - Severe respiratory distress
           - Acute heart failure
           - Acute abdominal pain with systemic symptoms
           - Multi-organ dysfunction
        
        3. METABOLIC EMERGENCIES:
           - Diabetic ketoacidosis
           - Suspected lactic acidosis
           - Drug overdose or poisoning
           - Severe dehydration
        
        4. POST-RESUSCITATION:
           - After cardiac arrest
           - Post-operative complications
           - Trauma with shock
           - Major bleeding events
        
        5. MONITORING SITUATIONS:
           - ICU patients with shock
           - Patients on high-dose vasopressors
           - During aggressive fluid resuscitation
           - Monitoring response to sepsis treatment
        
        TEST SPECIFICATIONS:
        - Normal value: 0.5-2.0 mmol/L (4.5-18 mg/dL)
        - Elevated: 2-4 mmol/L (concerning)
        - Severely elevated: >4 mmol/L (critical)
        - Serial monitoring every 6 hours in severe cases
        - Urgency: STAT for suspected sepsis/shock
        """
    
    def _create_blood_culture_test_prompt(self) -> str:
        """
        Clinical decision prompt for blood cultures (find bacteria in bloodstream)
        """
        return """
        BLOOD CULTURE TEST DECISION PROTOCOL:
        
        REQUEST BLOOD CULTURES IF ANY OF THE FOLLOWING:
        
        1. FEVER WITH HIGH-RISK FEATURES:
           - Temperature >38.3°C (101°F) with systemic symptoms
           - Fever with chills/rigors
           - Fever in immunocompromised patient
           - Fever with hemodynamic instability
        
        2. SEPSIS CRITERIA:
           - SIRS criteria + suspected infection
           - qSOFA score ≥2
           - Organ dysfunction with infection
           - Septic shock
        
        3. ENDOCARDITIS SUSPICION:
           - New heart murmur with fever
           - Known valve disease with fever
           - Prosthetic valve with fever
           - IV drug use with fever
        
        4. DEVICE-RELATED INFECTIONS:
           - Central line-associated bloodstream infection
           - Pacemaker/ICD with fever
           - Prosthetic joint with systemic symptoms
           - Urinary catheter with sepsis
        
        5. SPECIFIC POPULATIONS:
           - Neutropenic fever
           - Post-splenectomy with fever
           - Recent hospitalization with fever
           - Healthcare-associated infections
        
        TEST SPECIFICATIONS:
        - Collect before antibiotics if possible
        - Minimum 2 sets from different sites
        - 20-30 mL blood per culture bottle
        - Timing: Within 45 minutes of fever spike
        - Incubation: 5 days standard, longer if indicated
        """
    
    def _create_respiratory_pcr_test_prompt(self) -> str:
        """
        Clinical decision prompt for respiratory PCR panel (COVID/Flu/RSV, etc.)
        """
        return """
        RESPIRATORY PCR PANEL TEST DECISION PROTOCOL:
        
        REQUEST RESPIRATORY PCR TESTING IF ANY OF THE FOLLOWING:
        
        1. ACUTE RESPIRATORY SYMPTOMS:
           - Fever with cough
           - Shortness of breath
           - Sore throat with systemic symptoms
           - Rhinorrhea with fever
        
        2. COVID-19 SCREENING:
           - Any COVID-19 symptoms
           - Close contact with confirmed case
           - Pre-procedure screening
           - Return to work/school requirements
        
        3. INFLUENZA TESTING:
           - Flu-like illness during flu season
           - High-risk patients with respiratory symptoms
           - Outbreak investigation
           - Antiviral treatment consideration
        
        4. RSV AND OTHER VIRUSES:
           - Bronchiolitis in infants
           - Elderly with respiratory symptoms
           - Immunocompromised patients
           - Hospital admission with respiratory illness
        
        5. DIFFERENTIAL DIAGNOSIS:
           - Pneumonia workup
           - Distinguishing viral vs bacterial
           - Contact precaution decisions
           - Treatment guidance
        
        PANEL INCLUDES:
        - SARS-CoV-2 (COVID-19)
        - Influenza A and B
        - Respiratory Syncytial Virus (RSV)
        - Parainfluenza viruses
        - Human metapneumovirus
        - Rhinovirus/Enterovirus
        - Adenovirus
        - Mycoplasma pneumoniae
        
        TEST SPECIFICATIONS:
        - Sample: Nasopharyngeal swab preferred
        - Timing: Within 7 days of symptom onset
        - Results: Typically 1-4 hours (rapid PCR)
        - Sensitivity: Very high for included pathogens
        """
    
    async def request_troponin_test(self, clinical_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Request troponin test for heart damage assessment"""
        try:
            request_id = str(uuid.uuid4())
            
            test_request = {
                "request_id": request_id,
                "patient_id": self.patient_id,
                "test_type": "troponin",
                "test_name": "Troponin (Heart Damage Check)",
                "indication": clinical_data.get("indication", "Chest pain evaluation"),
                "urgency": clinical_data.get("urgency", "STAT"),
                "ordered_by": "AI Agent",
                "order_time": datetime.utcnow().isoformat(),
                "expected_results": "Within 1 hour",
                "clinical_notes": clinical_data.get("clinical_notes", "")
            }
            
            self.pending_requests[request_id] = test_request
            
            logger.info(f"Troponin test requested for patient {self.patient_id}: {request_id}")
            
            return {
                "success": True,
                "request_id": request_id,
                "test_type": "troponin",
                "message": "Troponin test requested successfully",
                "expected_time": "1 hour"
            }
            
        except Exception as e:
            logger.error(f"Failed to request troponin test for patient {self.patient_id}: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to request troponin test"
            }
    
    async def request_d_dimer_test(self, clinical_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Request D-dimer test for blood clot screening"""
        try:
            request_id = str(uuid.uuid4())
            
            test_request = {
                "request_id": request_id,
                "patient_id": self.patient_id,
                "test_type": "d_dimer",
                "test_name": "D-dimer (Blood Clot Screen)",
                "indication": clinical_data.get("indication", "VTE evaluation"),
                "urgency": clinical_data.get("urgency", "STAT"),
                "ordered_by": "AI Agent",
                "order_time": datetime.utcnow().isoformat(),
                "expected_results": "Within 2 hours",
                "clinical_notes": clinical_data.get("clinical_notes", "")
            }
            
            self.pending_requests[request_id] = test_request
            
            logger.info(f"D-dimer test requested for patient {self.patient_id}: {request_id}")
            
            return {
                "success": True,
                "request_id": request_id,
                "test_type": "d_dimer",
                "message": "D-dimer test requested successfully",
                "expected_time": "2 hours"
            }
            
        except Exception as e:
            logger.error(f"Failed to request D-dimer test for patient {self.patient_id}: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to request D-dimer test"
            }
    
    async def request_lactate_test(self, clinical_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Request lactate test for stress/oxygen debt assessment"""
        try:
            request_id = str(uuid.uuid4())
            
            test_request = {
                "request_id": request_id,
                "patient_id": self.patient_id,
                "test_type": "lactate",
                "test_name": "Lactate (Body Stress/Oxygen Debt Signal)",
                "indication": clinical_data.get("indication", "Sepsis/shock evaluation"),
                "urgency": clinical_data.get("urgency", "STAT"),
                "ordered_by": "AI Agent",
                "order_time": datetime.utcnow().isoformat(),
                "expected_results": "Within 30 minutes",
                "clinical_notes": clinical_data.get("clinical_notes", "")
            }
            
            self.pending_requests[request_id] = test_request
            
            logger.info(f"Lactate test requested for patient {self.patient_id}: {request_id}")
            
            return {
                "success": True,
                "request_id": request_id,
                "test_type": "lactate",
                "message": "Lactate test requested successfully",
                "expected_time": "30 minutes"
            }
            
        except Exception as e:
            logger.error(f"Failed to request lactate test for patient {self.patient_id}: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to request lactate test"
            }
    
    async def request_blood_culture_test(self, clinical_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Request blood culture test to find bacteria in bloodstream"""
        try:
            request_id = str(uuid.uuid4())
            
            test_request = {
                "request_id": request_id,
                "patient_id": self.patient_id,
                "test_type": "blood_cultures",
                "test_name": "Blood Cultures (Find Bacteria in Bloodstream)",
                "indication": clinical_data.get("indication", "Sepsis evaluation"),
                "urgency": clinical_data.get("urgency", "STAT"),
                "ordered_by": "AI Agent",
                "order_time": datetime.utcnow().isoformat(),
                "expected_results": "Preliminary 24 hours, final 5 days",
                "clinical_notes": clinical_data.get("clinical_notes", "Collect before antibiotics"),
                "special_instructions": "2 sets from different sites, 20-30 mL per bottle"
            }
            
            self.pending_requests[request_id] = test_request
            
            logger.info(f"Blood culture test requested for patient {self.patient_id}: {request_id}")
            
            return {
                "success": True,
                "request_id": request_id,
                "test_type": "blood_cultures",
                "message": "Blood culture test requested successfully",
                "expected_time": "24 hours preliminary"
            }
            
        except Exception as e:
            logger.error(f"Failed to request blood culture test for patient {self.patient_id}: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to request blood culture test"
            }
    
    async def request_respiratory_pcr_test(self, clinical_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """Request respiratory PCR panel for COVID/Flu/RSV etc."""
        try:
            request_id = str(uuid.uuid4())
            
            test_request = {
                "request_id": request_id,
                "patient_id": self.patient_id,
                "test_type": "respiratory_pcr",
                "test_name": "Respiratory PCR Panel (COVID/Flu/RSV, etc.)",
                "indication": clinical_data.get("indication", "Respiratory symptoms"),
                "urgency": clinical_data.get("urgency", "Routine"),
                "ordered_by": "AI Agent",
                "order_time": datetime.utcnow().isoformat(),
                "expected_results": "Within 4 hours",
                "clinical_notes": clinical_data.get("clinical_notes", ""),
                "panel_includes": [
                    "SARS-CoV-2 (COVID-19)",
                    "Influenza A and B", 
                    "RSV",
                    "Parainfluenza",
                    "Human metapneumovirus",
                    "Rhinovirus/Enterovirus",
                    "Adenovirus",
                    "Mycoplasma pneumoniae"
                ]
            }
            
            self.pending_requests[request_id] = test_request
            
            logger.info(f"Respiratory PCR test requested for patient {self.patient_id}: {request_id}")
            
            return {
                "success": True,
                "request_id": request_id,
                "test_type": "respiratory_pcr",
                "message": "Respiratory PCR panel requested successfully",
                "expected_time": "4 hours"
            }
            
        except Exception as e:
            logger.error(f"Failed to request respiratory PCR test for patient {self.patient_id}: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Failed to request respiratory PCR test"
            }
    
    async def get_test_recommendations(self, patient_data: Dict[str, Any]) -> List[str]:
        """
        Analyze patient data and recommend appropriate tests
        """
        recommendations = []
        
        symptoms = patient_data.get("symptoms", [])
        vital_signs = patient_data.get("vital_signs", {})
        history = patient_data.get("history", {})
        
        # Check for chest pain or cardiac symptoms
        if any(symptom in ["chest_pain", "shortness_of_breath", "chest_pressure"] for symptom in symptoms):
            recommendations.append("troponin")
        
        # Check for signs of blood clots
        if any(symptom in ["leg_swelling", "sudden_shortness_of_breath", "pleuritic_chest_pain"] for symptom in symptoms):
            recommendations.append("d_dimer")
        
        # Check for sepsis/shock signs
        if any(symptom in ["fever", "altered_mental_status", "hypotension"] for symptom in symptoms):
            if vital_signs.get("temperature", 0) > 38.3 or vital_signs.get("systolic_bp", 120) < 90:
                recommendations.append("lactate")
                recommendations.append("blood_cultures")
        
        # Check for respiratory symptoms
        if any(symptom in ["cough", "fever", "sore_throat", "rhinorrhea"] for symptom in symptoms):
            recommendations.append("respiratory_pcr")
        
        return recommendations
    
    def get_pending_requests(self) -> List[Dict[str, Any]]:
        """Get all pending test requests"""
        return list(self.pending_requests.values())
    
    # 以下方法已移除 - 未被使用
    # def get_completed_tests(self) -> List[Dict[str, Any]]:
    #     """Get all completed tests"""
    #     return self.completed_tests
    
    # def mark_test_completed(self, request_id: str, results: Dict[str, Any]):
    #     """Mark a test as completed with results"""
    #     if request_id in self.pending_requests:
    #         completed_test = self.pending_requests.pop(request_id)
    #         completed_test["completion_time"] = datetime.utcnow().isoformat()
    #         completed_test["results"] = results
    #         completed_test["status"] = "completed"
    #         self.completed_tests.append(completed_test)
    #         
    #         logger.info(f"Test marked as completed: {request_id}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get tool status information"""
        return {
            "tool": "TestRequestTools",
            "status": self.status,
            "patient_id": self.patient_id,
            "pending_requests": len(self.pending_requests),
            "completed_tests": len(self.completed_tests),
            "supported_tests": [
                "troponin (heart damage check)",
                "d_dimer (blood clot screen)",
                "lactate (body stress/oxygen debt signal)", 
                "blood_cultures (find bacteria in bloodstream)",
                "respiratory_pcr (COVID/Flu/RSV, etc.)"
            ]
        }