"""
Medical AI Agent System
Main application entry point for the medical examination report processing system.

This system provides:
1. A planner model that manages patient subagents
2. Patient subagents that process medical examination reports
3. Automatic agent lifecycle management (create, monitor, delete)
4. REST API for interacting with the system
"""

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import uvicorn

from api.unified_routes import router, initialize_services, shutdown_services
from database import create_tables
from config import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("Starting Medical AI Agent System")
    
    try:
        # Create database tables
        create_tables()
        logger.info("Database tables created/verified")
        
        # Initialize services
        await initialize_services()
        logger.info("Services initialized")
        
        logger.info("Medical AI Agent System started successfully")
        
    except Exception as e:
        logger.error(f"Failed to start system: {e}")
        raise
    
    yield
    
    # Shutdown
    try:
        await shutdown_services()
        logger.info("Services shut down successfully")
    except Exception as e:
        logger.error(f"Error during shutdown: {e}")
    logger.info("Shutting down Medical AI Agent System")

# Create FastAPI application
app = FastAPI(
    title="Medical AI Agent System",
    description="AI agent system for processing medical examination reports",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api/v1")

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    """Root endpoint with system information"""
    return {
        "message": "Medical AI Agent System",
        "version": "1.0.0",
        "description": "AI agent system for processing medical examination reports",
        "dashboard": "/api/v1/dashboard",
        "endpoints": {
            "dashboard": "/api/v1/dashboard",
            "health": "/api/v1/health",
            "planner_status": "/api/v1/planner/status",
            "create_patient": "/api/v1/patients",
            "add_report": "/api/v1/patients/{patient_id}/reports",
            "test_processing": "/api/v1/test/trigger-processing",
            "api_key_management": "/api/v1/config/api-key",
            "gemini_status": "/api/v1/config/gemini-status"
        }
    }

if __name__ == "__main__":
    # Run the application
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.ENVIRONMENT == "development",
        log_level=settings.LOG_LEVEL.lower()
    )
