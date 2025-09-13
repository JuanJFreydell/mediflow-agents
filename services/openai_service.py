"""
OpenAI Service Client
Interfaces with the Node.js OpenAI backend service for AI inference.
"""

import asyncio
import aiohttp
import logging
from typing import Dict, Any, Optional
import json

logger = logging.getLogger(__name__)

class OpenAIService:
    """
    Client for communicating with Node.js OpenAI backend service
    """
    
    def __init__(self, service_url: str = "http://localhost:3000"):
        self.service_url = service_url
        self.timeout = 30  # seconds
        
    async def get_inference(self, prompt: str) -> Dict[str, Any]:
        """
        Call Node.js OpenAI service for inference
        
        Args:
            prompt: The prompt to send to OpenAI
            
        Returns:
            Dictionary with success status and response/error
        """
        try:
            async with aiohttp.ClientSession() as session:
                payload = {"prompt": prompt}
                
                async with session.post(
                    f"{self.service_url}/openai_inference",
                    json=payload,
                    timeout=aiohttp.ClientTimeout(total=self.timeout)
                ) as response:
                    
                    if response.status == 200:
                        result = await response.json()
                        logger.info(f"OpenAI service call successful")
                        return result
                    else:
                        error_text = await response.text()
                        logger.error(f"OpenAI service error {response.status}: {error_text}")
                        return {
                            "success": False,
                            "error": f"HTTP {response.status}: {error_text}"
                        }
                        
        except asyncio.TimeoutError:
            error_msg = f"OpenAI service timeout after {self.timeout}s"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
            
        except aiohttp.ClientError as e:
            error_msg = f"OpenAI service connection error: {str(e)}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
            
        except Exception as e:
            error_msg = f"OpenAI service unexpected error: {str(e)}"
            logger.error(error_msg)
            return {"success": False, "error": error_msg}
    
    async def health_check(self) -> bool:
        """
        Check if Node.js OpenAI service is healthy
        
        Returns:
            True if service is healthy, False otherwise
        """
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{self.service_url}/health",
                    timeout=aiohttp.ClientTimeout(total=5)
                ) as response:
                    return response.status == 200
                    
        except Exception as e:
            logger.warning(f"OpenAI service health check failed: {e}")
            return False
    
    def get_status(self) -> Dict[str, Any]:
        """Get service status information"""
        return {
            "service": "OpenAIService",
            "service_url": self.service_url,
            "timeout": self.timeout
        }