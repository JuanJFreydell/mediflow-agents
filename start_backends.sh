#!/bin/bash

# Medical AI Backend Integration Startup Script
# Starts both Node.js OpenAI service and Python Medical AI system

echo "🚀 Starting Medical AI Backend Integration..."

# Get the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"
cd "$SCRIPT_DIR"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Function to check if port is available
check_port() {
    local port=$1
    if lsof -i :$port >/dev/null 2>&1; then
        echo -e "${RED}❌ Port $port is already in use${NC}"
        echo "Please stop the service on port $port or choose a different port"
        return 1
    fi
    return 0
}

# Check if ports are available
echo "🔍 Checking port availability..."
if ! check_port 3000; then
    exit 1
fi

if ! check_port 8000; then
    exit 1
fi

echo -e "${GREEN}✅ Ports 3000 and 8000 are available${NC}"

# Function to start Node.js backend
start_node_backend() {
    echo -e "${YELLOW}📦 Starting Node.js OpenAI Backend (Port 3000)...${NC}"
    cd "$SCRIPT_DIR/mediflow-backend"
    
    # Check if node_modules exists
    if [ ! -d "node_modules" ]; then
        echo "📥 Installing Node.js dependencies..."
        npm install
    fi
    
    # Start Node.js backend in background
    npm start > ../logs/node_backend.log 2>&1 &
    NODE_PID=$!
    echo $NODE_PID > ../logs/node_backend.pid
    
    # Wait and check if it started successfully
    sleep 3
    if ps -p $NODE_PID > /dev/null; then
        echo -e "${GREEN}✅ Node.js backend started successfully (PID: $NODE_PID)${NC}"
        echo "📍 OpenAI Service: http://localhost:3000"
        echo "🔗 Health Check: http://localhost:3000/health"
    else
        echo -e "${RED}❌ Failed to start Node.js backend${NC}"
        echo "Check logs/node_backend.log for details"
        return 1
    fi
}

# Function to start Python backend
start_python_backend() {
    echo -e "${YELLOW}🐍 Starting Python Medical AI Backend (Port 8000)...${NC}"
    cd "$SCRIPT_DIR"
    
    # Check if virtual environment should be activated
    if [ -d "venv" ]; then
        echo "🔧 Activating virtual environment..."
        source venv/bin/activate
    fi
    
    # Install Python dependencies
    echo "📥 Installing Python dependencies..."
    pip install -r requirements.txt > logs/python_install.log 2>&1
    
    # Initialize database
    echo "🗃️ Initializing database..."
    python -c "from database import create_tables; create_tables()" > logs/db_init.log 2>&1
    
    # Start Python backend in background
    python main.py > logs/python_backend.log 2>&1 &
    PYTHON_PID=$!
    echo $PYTHON_PID > logs/python_backend.pid
    
    # Wait and check if it started successfully
    sleep 5
    if ps -p $PYTHON_PID > /dev/null; then
        echo -e "${GREEN}✅ Python backend started successfully (PID: $PYTHON_PID)${NC}"
        echo "📍 Medical AI API: http://localhost:8000"
        echo "🎛️ Dashboard: http://localhost:8000/dashboard"
        echo "📚 API Docs: http://localhost:8000/docs"
    else
        echo -e "${RED}❌ Failed to start Python backend${NC}"
        echo "Check logs/python_backend.log for details"
        return 1
    fi
}

# Create logs directory
mkdir -p logs

# Start both backends
start_node_backend
if [ $? -ne 0 ]; then
    exit 1
fi

start_python_backend
if [ $? -ne 0 ]; then
    # Kill Node.js backend if Python backend failed
    if [ -f "logs/node_backend.pid" ]; then
        NODE_PID=$(cat logs/node_backend.pid)
        kill $NODE_PID 2>/dev/null
        rm -f logs/node_backend.pid
    fi
    exit 1
fi

echo -e "${BLUE}===========================================${NC}"
echo -e "${GREEN}🎉 All backends started successfully!${NC}"
echo -e "${BLUE}===========================================${NC}"
echo ""
echo -e "${YELLOW}📡 Service Endpoints:${NC}"
echo "🟢 Node.js OpenAI Service:  http://localhost:3000"
echo "🟢 Python Medical AI API:   http://localhost:8000" 
echo "🟢 Dashboard:               http://localhost:8000/dashboard"
echo "🟢 API Documentation:       http://localhost:8000/docs"
echo ""
echo -e "${YELLOW}📋 Management:${NC}"
echo "📊 View logs:               tail -f logs/python_backend.log"
echo "📊 View Node.js logs:       tail -f logs/node_backend.log"
echo "🛑 Stop all services:       ./stop_backends.sh"
echo ""
echo -e "${YELLOW}🧪 Test Integration:${NC}"
echo "curl -X POST http://localhost:3000/openai_inference -H 'Content-Type: application/json' -d '{\"prompt\": \"Hello AI\"}'"
echo "curl -X GET http://localhost:8000/api/main-agent/status"
echo ""
echo "Press Ctrl+C to stop monitoring, or use ./stop_backends.sh to stop all services"

# Monitor both services
while true; do
    sleep 10
    
    # Check Node.js backend
    if [ -f "logs/node_backend.pid" ]; then
        NODE_PID=$(cat logs/node_backend.pid)
        if ! ps -p $NODE_PID > /dev/null; then
            echo -e "${RED}❌ Node.js backend stopped unexpectedly${NC}"
            break
        fi
    fi
    
    # Check Python backend  
    if [ -f "logs/python_backend.pid" ]; then
        PYTHON_PID=$(cat logs/python_backend.pid)
        if ! ps -p $PYTHON_PID > /dev/null; then
            echo -e "${RED}❌ Python backend stopped unexpectedly${NC}"
            break
        fi
    fi
done