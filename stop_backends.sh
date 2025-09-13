#!/bin/bash

# Stop all backend services

echo "🛑 Stopping Medical AI Backend Services..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Get the script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"
cd "$SCRIPT_DIR"

# Stop Python backend
if [ -f "logs/python_backend.pid" ]; then
    PYTHON_PID=$(cat logs/python_backend.pid)
    echo -e "${YELLOW}🐍 Stopping Python backend (PID: $PYTHON_PID)...${NC}"
    if ps -p $PYTHON_PID > /dev/null; then
        kill $PYTHON_PID
        echo -e "${GREEN}✅ Python backend stopped${NC}"
    else
        echo -e "${YELLOW}⚠️ Python backend was not running${NC}"
    fi
    rm -f logs/python_backend.pid
else
    echo -e "${YELLOW}⚠️ No Python backend PID file found${NC}"
fi

# Stop Node.js backend
if [ -f "logs/node_backend.pid" ]; then
    NODE_PID=$(cat logs/node_backend.pid)
    echo -e "${YELLOW}📦 Stopping Node.js backend (PID: $NODE_PID)...${NC}"
    if ps -p $NODE_PID > /dev/null; then
        kill $NODE_PID
        echo -e "${GREEN}✅ Node.js backend stopped${NC}"
    else
        echo -e "${YELLOW}⚠️ Node.js backend was not running${NC}"
    fi
    rm -f logs/node_backend.pid
else
    echo -e "${YELLOW}⚠️ No Node.js backend PID file found${NC}"
fi

# Kill any remaining processes on the ports
echo "🔍 Checking for remaining processes on ports 3000 and 8000..."

# Check port 3000
if lsof -i :3000 >/dev/null 2>&1; then
    echo -e "${YELLOW}🔨 Killing remaining processes on port 3000...${NC}"
    lsof -ti:3000 | xargs kill -9 2>/dev/null
fi

# Check port 8000
if lsof -i :8000 >/dev/null 2>&1; then
    echo -e "${YELLOW}🔨 Killing remaining processes on port 8000...${NC}"
    lsof -ti:8000 | xargs kill -9 2>/dev/null
fi

echo -e "${GREEN}✅ All backend services stopped${NC}"
echo "📋 Log files preserved in logs/ directory"