# Medical AI Agent System

An AI agent framework for processing medical examination reports with automatic patient subagent management.

## Overview

This system provides a comprehensive framework for processing medical examination reports using AI agents. The system consists of:

1. **Planner Model**: Manages the lifecycle of patient subagents
2. **Patient Subagents**: Process individual patient medical data
3. **Database Integration**: Stores patient data, reports, and analysis results
4. **REST API**: Provides endpoints for system interaction

## Key Features

- **Automatic Agent Management**: Creates and deletes patient subagents based on data availability
- **Four Main Actions**:
  - Create patient subagent when new patient data arrives
  - Monitor active patient agents
  - Process notifications from patient agents
  - Delete patient subagent after notification completion
- **Medical Report Processing**: AI-powered analysis of various medical examination types
- **Notification System**: Real-time notifications for analysis completion
- **Scalable Architecture**: Supports multiple concurrent patient agents

## System Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Database      │    │   Planner Model  │    │ Patient Agents  │
│                 │    │                  │    │                 │
│ - Patients      │◄──►│ - Agent Manager  │◄──►│ - Data Analysis │
│ - Reports       │    │ - Action Queue   │    │ - Notifications │
│ - Sessions      │    │ - Monitoring     │    │ - Lifecycle     │
│ - Notifications │    │                  │    │                 │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         ▲                       ▲                       ▲
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌──────────────────┐
                    │   REST API       │
                    │                  │
                    │ - Patient Mgmt   │
                    │ - Report Upload  │
                    │ - Status Check   │
                    │ - Health Monitor │
                    └──────────────────┘
```

## Installation

1. **Clone the repository**:
   ```bash
   git clone <repository-url>
   cd hophack
   ```

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables**:
   ```bash
   cp .env.example .env
   # Edit .env with your database and Redis configuration
   ```

4. **Set up the database**:
   ```bash
   # Install PostgreSQL and create database
   createdb medical_agent_db
   
   # The application will create tables automatically on startup
   ```

5. **Run the application**:
   ```bash
   python main.py
   ```

## API Endpoints

### Patient Management
- `POST /api/v1/patients` - Create a new patient
- `GET /api/v1/patients/{patient_id}` - Get patient information
- `GET /api/v1/patients/{patient_id}/reports` - Get patient medical reports
- `GET /api/v1/patients/{patient_id}/notifications` - Get patient notifications

### Medical Reports
- `POST /api/v1/patients/{patient_id}/reports` - Add medical report (triggers AI processing)

### System Status
- `GET /api/v1/planner/status` - Get planner status
- `GET /api/v1/planner/agents` - Get active agents information
- `GET /api/v1/health` - Health check

### Testing
- `POST /api/v1/test/trigger-processing` - Trigger test processing with sample data

## Usage Example

1. **Create a patient**:
   ```bash
   curl -X POST "http://localhost:8000/api/v1/patients" \
        -H "Content-Type: application/json" \
        -d '{
          "name": "John Doe",
          "date_of_birth": "1985-06-15",
          "gender": "M",
          "contact_info": {"email": "john@example.com"}
        }'
   ```

2. **Add a medical report**:
   ```bash
   curl -X POST "http://localhost:8000/api/v1/patients/{patient_id}/reports" \
        -H "Content-Type: application/json" \
        -d '{
          "report_type": "blood_test",
          "report_data": {
            "hemoglobin": 14.5,
            "wbc": 7500,
            "platelets": 280000,
            "glucose": 95
          }
        }'
   ```

3. **Check processing status**:
   ```bash
   curl "http://localhost:8000/api/v1/planner/status"
   ```

## Configuration

The system can be configured through environment variables:

- `DATABASE_URL`: PostgreSQL database connection string
- `REDIS_URL`: Redis connection string (for future caching)
- `MAX_PATIENT_AGENTS`: Maximum number of concurrent patient agents
- `AGENT_TIMEOUT`: Agent timeout in seconds
- `LOG_LEVEL`: Logging level (DEBUG, INFO, WARNING, ERROR)

## Database Schema

### Patients
- `id`: Unique patient identifier
- `name`: Patient name
- `date_of_birth`: Patient date of birth
- `gender`: Patient gender
- `contact_info`: Contact information (JSON)
- `created_at`, `updated_at`: Timestamps

### Medical Reports
- `id`: Unique report identifier
- `patient_id`: Reference to patient
- `report_type`: Type of medical report
- `report_data`: Raw report data (JSON)
- `analysis_results`: AI analysis results (JSON)
- `status`: Report processing status
- `created_at`, `updated_at`: Timestamps

### Agent Sessions
- `id`: Unique session identifier
- `patient_id`: Reference to patient
- `session_type`: Type of agent session
- `status`: Session status
- `created_at`, `terminated_at`: Timestamps
- `metadata`: Additional session information (JSON)

### Notifications
- `id`: Unique notification identifier
- `agent_session_id`: Reference to agent session
- `notification_type`: Type of notification
- `message`: Notification message
- `data`: Additional notification data (JSON)
- `status`: Notification status
- `created_at`, `sent_at`: Timestamps

## Development

### Running Tests
```bash
pytest
```

### Code Structure
```
hophack/
├── agents/                 # AI agent implementations
│   ├── planner.py         # Main planner model
│   └── patient_agent.py   # Patient subagent
├── api/                   # REST API
│   └── routes.py         # API endpoints
├── database/             # Database models and connection
│   ├── models.py         # SQLAlchemy models
│   └── database.py       # Database connection
├── services/             # Business logic services
│   └── patient_service.py # Patient data service
├── config.py             # Configuration
├── main.py              # Application entry point
└── requirements.txt     # Dependencies
```

## Future Enhancements

- Integration with actual AI/ML models for medical analysis
- Real-time WebSocket notifications
- Advanced agent scheduling and load balancing
- Integration with external medical systems
- Comprehensive logging and monitoring
- Authentication and authorization
- Data encryption and security features

## License

This project is licensed under the MIT License.
