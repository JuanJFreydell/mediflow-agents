# Medical AI Agent System

An intelligent medical AI agent system for automated patient data analysis and medical decision support.

## System Architecture

```
Database API → Main Agent → Patient Agent → 3 Tools → Email Notification
     ↓              ↓              ↓           ↓            ↓
patient_id    <build_agent>    Permanent    Tool Status   Real Email
              <cancel_agent>    Context      to Main       Delivery
```

### Core Components

1. **Main Agent** - Monitors database API, makes decisions to create/cancel Patient Agents
2. **Patient Agent** - Permanent context holder, coordinates 3 tools for medical analysis
3. **Three Specialized Tools**:
   - **Diagnose Tool**: Medical diagnostic analysis
   - **Test Request Tool**: Medical test ordering (supports 5 test types)
   - **Notification Tool**: Email notification system
4. **Database Access Tool**: Database operations and data management

### Data Flow

- **Main Agent Input**: `patient_id` from database API
- **Main Agent Output**: `<build_agent>` or `<cancel_agent>` commands
- **Patient Agent Input**: `patient_id` (permanent context)
- **Patient Agent Output**: Tool execution status returned to main model
- **Diagnose Tool**: Input `{medical_history}{patient_data}` → Output `[conclusion]` or `<need further help>` or `<need further test>`
- **Test Request Tool**: Input `[conclusion]` → Output `<need further test> <test_label>` or `<no further test>`
- **Notification Tool**: Input patient email → Output real email delivery

## File Structure

```
/agents/
├── main_agent.py              # Main Agent (planner)
├── patient_agent.py           # Patient Agent (subagent with permanent context)
└── tools/
    ├── diagnose_api_tool.py    # Medical diagnosis analysis
    ├── test_request_tools.py   # Medical test requests (5 supported tests)
    ├── notification_tool.py    # Email notification system
    └── database_access_tool.py # Database operations

/database/
├── __init__.py                # Database models and connection
└── models.py                  # SQLAlchemy models

/services/
├── gemini_service.py          # AI service integration
└── email_service.py           # Email delivery service

/static/                       # Frontend dashboard files
/templates/                    # HTML templates
config.py                      # System configuration
main.py                        # Application entry point
requirements.txt               # Python dependencies
```

## Quick Deployment

### 1. Environment Setup

```bash
# Python 3.8+ required
python --version

# Install dependencies
pip install -r requirements.txt
```

### 2. Database Deployment

#### Option A: SQLite (Development)
```bash
# Auto-configured, no additional setup needed
python -c "from database import create_tables; create_tables()"
```

#### Option B: PostgreSQL (Production)
```bash
# Install PostgreSQL
sudo apt-get install postgresql postgresql-contrib  # Ubuntu
# or
brew install postgresql  # macOS

# Create database
sudo -u postgres psql
CREATE DATABASE medical_ai_system;
CREATE USER medical_user WITH PASSWORD 'your_password';
GRANT ALL PRIVILEGES ON DATABASE medical_ai_system TO medical_user;
\q

# Update config.py
DATABASE_URL = "postgresql://medical_user:your_password@localhost:5432/medical_ai_system"
```

### 3. Email Service Setup

#### Option A: Gmail SMTP (Simple)
```python
# In config.py
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USERNAME = "your-email@gmail.com"
SMTP_PASSWORD = "your-app-password"  # Generate app password with 2FA enabled
```

#### Option B: SendGrid API (Production)
```bash
pip install sendgrid
export SENDGRID_API_KEY='your-sendgrid-api-key'
```

### 4. AI Service Configuration

```bash
# Set Gemini AI API Key
export GEMINI_API_KEY='your-gemini-api-key'
```

### 5. Launch System

```bash
# Initialize database
python -c "from database import create_tables; create_tables()"

# Start system
python main.py

# Access points:
# - API: http://localhost:8000
# - Dashboard: http://localhost:8000/dashboard  
# - API Docs: http://localhost:8000/docs
```

## Frontend Deployment

### Current Frontend
- ✅ Visualization Dashboard (HTML+CSS+JavaScript)
- ✅ Real-time WebSocket connections
- ✅ Agent status monitoring interface

```bash
# Access after system startup
http://localhost:8000/dashboard
```

### Advanced Frontend (Optional)

#### React.js
```bash
npx create-react-app medical-frontend
cd medical-frontend
npm install axios socket.io-client react-router-dom
npm start  # http://localhost:3000
```

#### Vue.js
```bash
npm create vue@latest medical-frontend
cd medical-frontend
npm install axios socket.io-client vue-router
npm run dev  # http://localhost:5173
```

## API Endpoints

### Core APIs
```bash
# Submit patient medical data
POST /api/patients/{patient_id}/medical-data
{
  "type": "troponin",
  "data": {"troponin_level": 0.05},
  "symptoms": ["chest_pain"]
}

# Get Patient Agent status
GET /api/patients/{patient_id}/status

# Get Main Agent status
GET /api/main-agent/status

# WebSocket real-time updates
WS /ws/patient/{patient_id}
```

## Configuration

### Main Configuration (config.py)
```python
# Database
DATABASE_URL = "sqlite:///./medical_ai_system.db"

# AI Service
GEMINI_API_KEY = "your-api-key"

# Email
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_USERNAME = "your-email@gmail.com"
SMTP_PASSWORD = "your-app-password"

# System
MAX_PATIENT_AGENTS = 100
AGENT_TIMEOUT = 3600

# Supported Medical Tests
SUPPORTED_TESTS = [
    "troponin",        # Heart damage check
    "d_dimer",         # Blood clot screening
    "lactate",         # Body stress/oxygen debt signal
    "blood_cultures",  # Bacteria in bloodstream
    "respiratory_pcr"  # COVID/Flu/RSV testing
]
```

## Database Schema

```sql
-- Auto-created tables
patients (id, name, date_of_birth, gender, contact_info, created_at, updated_at)
medical_reports (id, patient_id, report_type, report_data, analysis_results, status, created_at, updated_at)
agent_sessions (id, patient_id, session_type, status, created_at, terminated_at, session_metadata)
notifications (id, agent_session_id, notification_type, message, data, status, created_at, sent_at)
```

## Testing

### Create Test Patient
```python
python -c "
from database import get_session, Patient
from datetime import datetime

with get_session() as db:
    patient = Patient(
        id='test-patient-001',
        name='John Doe',
        date_of_birth=datetime(1980, 5, 15),
        gender='male',
        contact_info={'email': 'test@example.com', 'phone': '555-0123'}
    )
    db.add(patient)
    db.commit()
    print('Test patient created successfully')
"
```

### Test API
```bash
curl -X POST "http://localhost:8000/api/patients/test-patient-001/medical-data" \
     -H "Content-Type: application/json" \
     -d '{
       "type": "troponin",
       "data": {"troponin_level": 0.05},
       "symptoms": ["chest_pain"]
     }'
```

## Deployment Checklist

### Development Environment
- [ ] Python 3.8+ installed
- [ ] Dependencies installed (`pip install -r requirements.txt`)
- [ ] Database initialized (`create_tables()`)
- [ ] AI API key configured
- [ ] Email service configured
- [ ] System starts successfully (`python main.py`)
- [ ] Dashboard accessible (`http://localhost:8000/dashboard`)

### Production Environment
- [ ] PostgreSQL database deployed
- [ ] Email service API configured (SendGrid, etc.)
- [ ] HTTPS certificates configured
- [ ] Reverse proxy setup (nginx/Apache)
- [ ] Logging system configured
- [ ] Monitoring system deployed
- [ ] Backup strategy implemented
- [ ] Security audit completed

## Troubleshooting

### Common Issues

1. **Database Connection Failed**
```bash
python -c "from database import get_session; print('Database connection OK')"
```

2. **AI API Call Failed**
```bash
echo $GEMINI_API_KEY
python -c "from services.gemini_service import GeminiService; print(GeminiService().client)"
```

3. **Email Sending Failed**
```bash
tail -f logs/medical_ai.log | grep -i email
```

## System Update

```bash
# Stop system
pkill -f "python main.py"

# Update code
git pull

# Update dependencies
pip install -r requirements.txt

# Restart system
python main.py
```

---

**Status**: ✅ Ready for deployment  
**Version**: v1.0