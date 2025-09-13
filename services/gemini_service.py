import logging
from typing import Dict, Any, Optional
import asyncio
from google import genai
from config import settings
from .openai_service import OpenAIService

logger = logging.getLogger(__name__)

class GeminiService:
    """
    Service for interacting with Google Gemini API for medical analysis.
    Handles API key management and medical data analysis.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or settings.GEMINI_API_KEY
        self.client = None
        self.model = settings.GEMINI_MODEL
        self.max_tokens = settings.GEMINI_MAX_TOKENS
        self.temperature = settings.GEMINI_TEMPERATURE
        
        # Initialize OpenAI service as fallback
        self.openai_service = OpenAIService()
        
        if self.api_key:
            self._initialize_client()
    
    def _initialize_client(self):
        """Initialize the Gemini client with API key"""
        try:
            # Set the API key in environment for the client
            import os
            os.environ['GEMINI_API_KEY'] = self.api_key
            
            # Initialize client
            self.client = genai.Client()
            logger.info("Gemini client initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize Gemini client: {e}")
            raise
    
    def set_api_key(self, api_key: str):
        """Set a new API key and reinitialize client"""
        self.api_key = api_key
        self._initialize_client()
        logger.info("API key updated and client reinitialized")
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test the API connection with a simple query"""
        try:
            if not self.client:
                return {"success": False, "message": "Client not initialized"}
            
            # Simple test query
            response = self.client.models.generate_content(
                model=self.model,
                contents="Hello, please respond with 'API connection successful'"
            )
            
            return {
                "success": True,
                "response": response.text,
                "model": self.model
            }
            
        except Exception as e:
            logger.error(f"API connection test failed: {e}")
            return {
                "success": False,
                "message": str(e)
            }
    
    async def analyze_medical_data(self, data_type: str = None, data: Dict[str, Any] = None, custom_prompt: str = None, report_type: str = None, report_data: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Analyze medical data using Gemini AI with OpenAI fallback.
        Supports both old and new calling patterns.
        """
        # Handle different calling patterns
        if report_type and report_data:
            # Old pattern
            data_type = report_type
            data = report_data
        
        try:
            # Try Gemini first
            if self.client:
                logger.info("Using Gemini AI for medical analysis")
                result = await self._analyze_with_gemini(data_type, data, custom_prompt)
                if result["success"]:
                    return result
                else:
                    logger.warning(f"Gemini analysis failed: {result.get('message', 'Unknown error')}")
            else:
                logger.warning("Gemini client not initialized")
            
        except Exception as e:
            logger.warning(f"Gemini analysis failed with exception: {e}")
        
        # Fallback to OpenAI
        logger.info("Falling back to OpenAI for medical analysis")
        return await self._analyze_with_openai(data_type, data, custom_prompt)
    
    async def _analyze_with_gemini(self, data_type: str, data: Dict[str, Any], custom_prompt: str = None) -> Dict[str, Any]:
        """Analyze using Gemini AI"""
        try:
            # Create analysis prompt
            if custom_prompt:
                prompt = custom_prompt
            else:
                prompt = self._create_analysis_prompt(data_type, data)
            
            # Generate analysis
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt
            )
            
            # Parse the response
            analysis_result = self._parse_analysis_response(response.text, data_type)
            
            return {
                "success": True,
                "analysis": analysis_result,
                "raw_response": response.text,
                "provider": "gemini"
            }
            
        except Exception as e:
            return {
                "success": False,
                "message": str(e),
                "provider": "gemini"
            }
    
    async def _analyze_with_openai(self, data_type: str, data: Dict[str, Any], custom_prompt: str = None) -> Dict[str, Any]:
        """Analyze using OpenAI via Node.js service"""
        try:
            # Create prompt
            if custom_prompt:
                prompt = custom_prompt
            else:
                prompt = self._create_analysis_prompt(data_type, data)
            
            # Call OpenAI service
            openai_result = await self.openai_service.get_inference(prompt)
            
            if openai_result.get("success"):
                # Parse OpenAI response
                analysis_result = self._parse_analysis_response(openai_result["response"], data_type)
                
                return {
                    "success": True,
                    "analysis": analysis_result,
                    "raw_response": openai_result["response"],
                    "provider": "openai"
                }
            else:
                return {
                    "success": False,
                    "message": openai_result.get("error", "OpenAI service failed"),
                    "provider": "openai"
                }
                
        except Exception as e:
            return {
                "success": False,
                "message": str(e),
                "provider": "openai"
            }
    
    def _create_analysis_prompt(self, report_type: str, report_data: Dict[str, Any]) -> str:
        """Create a specialized prompt for medical analysis"""
        
        base_prompt = f"""
You are a medical AI assistant analyzing {report_type} data. Please provide a comprehensive analysis in the following JSON format:

{{
    "findings": {{
        "summary": "Brief summary of findings",
        "abnormal_values": ["list of any abnormal values"],
        "normal_values": ["list of normal values"],
        "clinical_significance": "Explanation of clinical significance"
    }},
    "risk_assessment": {{
        "risk_level": "low/medium/high/critical",
        "risk_factors": ["list of risk factors"],
        "explanation": "Explanation of risk assessment"
    }},
    "recommendations": [
        "Specific recommendation 1",
        "Specific recommendation 2",
        "Specific recommendation 3"
    ],
    "follow_up": {{
        "urgency": "routine/urgent/emergency",
        "timeline": "When follow-up should occur",
        "specialist_referral": "Whether specialist referral is needed"
    }},
    "confidence_score": 0.85
}}

Medical Data to Analyze:
{report_data}

Please provide a thorough medical analysis focusing on:
1. Identification of any abnormal values or patterns
2. Clinical significance of findings
3. Risk assessment based on medical standards
4. Specific, actionable recommendations
5. Appropriate follow-up care suggestions

Respond only with valid JSON format.
"""
        
        # Add specific prompts based on report type
        if report_type == "blood_test":
            base_prompt += """

For blood test analysis, pay special attention to:
- Complete Blood Count (CBC) values
- Metabolic panel results
- Liver function tests
- Kidney function tests
- Lipid panel results
- Any values outside normal ranges
"""
        elif report_type == "xray":
            base_prompt += """

For X-ray analysis, focus on:
- Lung field clarity
- Heart size and shape
- Bone structure integrity
- Any masses or abnormalities
- Comparison with normal anatomy
"""
        elif report_type == "mri":
            base_prompt += """

For MRI analysis, examine:
- Brain structure and anatomy
- White matter integrity
- Ventricular system
- Any masses or lesions
- Signal abnormalities
"""
        
        return base_prompt
    
    def _parse_analysis_response(self, response_text: str, report_type: str) -> Dict[str, Any]:
        """Parse the AI response into structured analysis results"""
        try:
            import json
            
            # Try to extract JSON from response
            # Sometimes the AI includes extra text, so we need to find the JSON part
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx != -1 and end_idx != -1:
                json_str = response_text[start_idx:end_idx]
                analysis = json.loads(json_str)
            else:
                # Fallback: create structured response from text
                analysis = self._create_fallback_analysis(response_text, report_type)
            
            return analysis
            
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse JSON response: {e}")
            # Create fallback analysis
            return self._create_fallback_analysis(response_text, report_type)
    
    def _create_fallback_analysis(self, response_text: str, report_type: str) -> Dict[str, Any]:
        """Create a fallback analysis structure when JSON parsing fails"""
        return {
            "findings": {
                "summary": "AI analysis completed",
                "abnormal_values": [],
                "normal_values": [],
                "clinical_significance": response_text[:500] + "..." if len(response_text) > 500 else response_text
            },
            "risk_assessment": {
                "risk_level": "medium",
                "risk_factors": [],
                "explanation": "Analysis completed with AI assistance"
            },
            "recommendations": [
                "Review findings with healthcare provider",
                "Follow up as recommended",
                "Maintain regular health monitoring"
            ],
            "follow_up": {
                "urgency": "routine",
                "timeline": "As recommended by healthcare provider",
                "specialist_referral": "Based on findings"
            },
            "confidence_score": 0.7,
            "raw_analysis": response_text
        }
    
    async def generate_recommendations(self, analysis_result: Dict[str, Any]) -> list:
        """Generate specific recommendations based on analysis results"""
        try:
            if not self.client:
                return ["Consult with healthcare provider"]
            
            prompt = f"""
Based on the following medical analysis, provide 3-5 specific, actionable recommendations:

Analysis Results:
{analysis_result}

Please provide recommendations that are:
1. Specific and actionable
2. Based on medical best practices
3. Appropriate for the risk level identified
4. Include timeline considerations

Format as a simple list, one recommendation per line.
"""
            
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt
            )
            
            # Parse recommendations from response
            recommendations = [rec.strip() for rec in response.text.split('\n') if rec.strip()]
            return recommendations[:5]  # Limit to 5 recommendations
            
        except Exception as e:
            logger.error(f"Failed to generate recommendations: {e}")
            return [
                "Consult with healthcare provider",
                "Follow up as recommended",
                "Maintain regular health monitoring"
            ]
    
    def get_status(self) -> Dict[str, Any]:
        """Get the current status of the Gemini service"""
        return {
            "api_key_configured": bool(self.api_key),
            "client_initialized": bool(self.client),
            "model": self.model,
            "max_tokens": self.max_tokens,
            "temperature": self.temperature
        }
