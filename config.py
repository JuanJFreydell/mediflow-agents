import os
from dotenv import load_dotenv

load_dotenv()

class Settings:
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./medical_agent.db")
    REDIS_URL: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "your-secret-key-here")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")
    
    # Agent settings
    MAX_PATIENT_AGENTS: int = int(os.getenv("MAX_PATIENT_AGENTS", "100"))
    AGENT_TIMEOUT: int = int(os.getenv("AGENT_TIMEOUT", "3600"))  # 1 hour
    NOTIFICATION_RETRY_ATTEMPTS: int = int(os.getenv("NOTIFICATION_RETRY_ATTEMPTS", "3"))
    
    # Gemini API settings
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "AQ.Ab8RN6ITO2otLy157tzFOUihAX5cG4xpVHYPd9DnZxeVpynPyw")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-pro")
    GEMINI_MAX_TOKENS: int = int(os.getenv("GEMINI_MAX_TOKENS", "8192"))
    GEMINI_TEMPERATURE: float = float(os.getenv("GEMINI_TEMPERATURE", "0.7"))
    
    # OpenAI service (Node.js backend) settings
    OPENAI_SERVICE_URL: str = os.getenv("OPENAI_SERVICE_URL", "http://localhost:3000")
    NODE_BACKEND_PORT: int = int(os.getenv("NODE_BACKEND_PORT", "3000"))
    PYTHON_BACKEND_PORT: int = int(os.getenv("PYTHON_BACKEND_PORT", "8000"))

settings = Settings()
