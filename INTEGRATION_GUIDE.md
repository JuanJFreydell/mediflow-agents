# Backend Integration Guide

## Current Structure
- **Python Backend** (Port 8000): Medical AI Agent System
- **Node.js Backend** (Port 3000): OpenAI inference service
- **React Frontend**: blood-test-quest

## Integration Options

### Option 1: Multi-Service Architecture (Recommended)

Keep both backends running independently and integrate via API calls:

```bash
# Start both services:
# Terminal 1: Python backend
cd /Users/wangbaiyi/Desktop/Penn/hophack
python main.py  # Runs on port 8000

# Terminal 2: Node.js backend  
cd /Users/wangbaiyi/Desktop/Penn/hophack/mediflow-backend
npm start  # Runs on port 3000
```

#### Python Integration Code
Add OpenAI service client to Python backend:

```python
# services/openai_service.py (NEW FILE)
import requests
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class OpenAIService:
    def __init__(self, node_service_url="http://localhost:3000"):
        self.node_service_url = node_service_url
    
    async def get_inference(self, prompt: str) -> Dict[str, Any]:
        """Call Node.js OpenAI service for inference"""
        try:
            response = requests.post(
                f"{self.node_service_url}/openai_inference",
                json={"prompt": prompt},
                timeout=30
            )
            return response.json()
        except Exception as e:
            logger.error(f"OpenAI service call failed: {e}")
            return {"success": False, "error": str(e)}
```

#### Update Gemini Service
Modify `services/gemini_service.py` to use OpenAI as fallback:

```python
# Add to services/gemini_service.py
from .openai_service import OpenAIService

class GeminiService:
    def __init__(self):
        # ... existing code ...
        self.openai_service = OpenAIService()
    
    async def analyze_medical_data(self, data_type: str, data: Dict, custom_prompt: str = None):
        """Try Gemini first, fallback to OpenAI"""
        try:
            # Try Gemini first
            result = await self._gemini_analysis(data_type, data, custom_prompt)
            return result
        except Exception as e:
            logger.warning(f"Gemini failed, using OpenAI: {e}")
            # Fallback to OpenAI via Node.js service
            prompt = custom_prompt or self._build_default_prompt(data_type, data)
            return await self.openai_service.get_inference(prompt)
```

### Option 2: Unified Python Backend

Move OpenAI functionality into Python:

```bash
# Install OpenAI Python SDK
cd /Users/wangbaiyi/Desktop/Penn/hophack
pip install openai

# Add to requirements.txt:
echo "openai>=1.0.0" >> requirements.txt
```

#### Create OpenAI Service in Python
```python
# services/openai_service.py
import openai
from typing import Dict, Any
import os

class OpenAIService:
    def __init__(self):
        openai.api_key = os.getenv('OPENAI_API_KEY')
        self.client = openai.OpenAI()
    
    async def get_completion(self, prompt: str) -> Dict[str, Any]:
        try:
            response = self.client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=1000,
                temperature=0.7
            )
            return {
                "success": True,
                "response": response.choices[0].message.content
            }
        except Exception as e:
            return {"success": False, "error": str(e)}
```

#### Add OpenAI Endpoint to Python API
```python
# Add to api/routes.py
@router.post("/openai_inference")
async def openai_inference(request: dict):
    """OpenAI inference endpoint"""
    from services.openai_service import OpenAIService
    
    prompt = request.get("prompt")
    if not prompt:
        raise HTTPException(status_code=400, detail="Prompt required")
    
    openai_service = OpenAIService()
    result = await openai_service.get_completion(prompt)
    return result
```

## Step-by-Step Integration

### For Option 1 (Multi-Service):

1. **Keep both backends running:**
```bash
# Terminal 1: Python backend
cd /Users/wangbaiyi/Desktop/Penn/hophack
python main.py

# Terminal 2: Node.js backend
cd /Users/wangbaiyi/Desktop/Penn/hophack/mediflow-backend  
npm start
```

2. **Update Python config:**
```python
# config.py
OPENAI_SERVICE_URL = "http://localhost:3000"
NODE_BACKEND_PORT = 3000
PYTHON_BACKEND_PORT = 8000
```

3. **Test integration:**
```bash
# Test Node.js service
curl -X POST http://localhost:3000/openai_inference \
  -H "Content-Type: application/json" \
  -d '{"prompt": "What is medical AI?"}'

# Test Python service
curl -X GET http://localhost:8000/api/main-agent/status
```

### For Option 2 (Unified Python):

1. **Install OpenAI in Python:**
```bash
cd /Users/wangbaiyi/Desktop/Penn/hophack
pip install openai
```

2. **Set environment variables:**
```bash
export OPENAI_API_KEY="your-openai-key"
export GEMINI_API_KEY="your-gemini-key"
```

3. **Update Python backend only:**
```bash
python main.py  # Single backend on port 8000
```

## Frontend Integration

Update your React frontend to point to the correct backend:

```javascript
// blood-test-quest/src/config/api.js
const API_CONFIG = {
  PYTHON_BACKEND: "http://localhost:8000",
  NODE_BACKEND: "http://localhost:3000",  // Only if using Option 1
  
  // API endpoints
  MEDICAL_DATA: "/api/patients/{patient_id}/medical-data",
  OPENAI_INFERENCE: "/openai_inference",
  AGENT_STATUS: "/api/patients/{patient_id}/status"
};

// For medical AI operations, use Python backend
// For OpenAI inference, use Node.js backend (Option 1) or Python backend (Option 2)
```

## Recommended Approach

**I recommend Option 1 (Multi-Service)** because:

1. **Separation of concerns**: Medical AI logic in Python, OpenAI service in Node.js
2. **Scalability**: Can scale services independently
3. **Technology strengths**: Python for AI/ML, Node.js for simple API services
4. **Easier maintenance**: Clear boundaries between services

## Deployment Script

```bash
#!/bin/bash
# deploy.sh

# Start Node.js backend
cd /Users/wangbaiyi/Desktop/Penn/hophack/mediflow-backend
npm install
npm start &
NODE_PID=$!

# Start Python backend  
cd /Users/wangbaiyi/Desktop/Penn/hophack
pip install -r requirements.txt
python -c "from database import create_tables; create_tables()"
python main.py &
PYTHON_PID=$!

# Start React frontend
cd /Users/wangbaiyi/Desktop/Penn/hophack/blood-test-quest
npm install
npm start &
REACT_PID=$!

echo "All services started:"
echo "Node.js backend: http://localhost:3000 (PID: $NODE_PID)"
echo "Python backend: http://localhost:8000 (PID: $PYTHON_PID)" 
echo "React frontend: http://localhost:3001 (PID: $REACT_PID)"

# To stop all services:
# kill $NODE_PID $PYTHON_PID $REACT_PID
```

## Next Steps

1. Choose integration option (1 or 2)
2. Follow the setup steps above
3. Test all endpoints
4. Update frontend to use correct API endpoints
5. Deploy using the provided script

The medical AI agent system will use both AI services (Gemini + OpenAI) for maximum reliability and capability.