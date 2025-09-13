import asyncio
import logging
from typing import Dict, Optional, List
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import uuid

from database import get_session, Patient, AgentSession, Notification
from agents.patient_agent import PatientAgent
from config import settings

logger = logging.getLogger(__name__)

class ActionType(Enum):
    CREATE_PATIENT_AGENT = "create_patient_agent"
    DELETE_PATIENT_AGENT = "delete_patient_agent"
    PROCESS_NOTIFICATION = "process_notification"
    MONITOR_AGENTS = "monitor_agents"

@dataclass
class PlannerAction:
    action_type: ActionType
    patient_id: str
    data: Optional[Dict] = None
    priority: int = 1  # 1 = highest, 5 = lowest
    created_at: datetime = None
    
    def __post_init__(self):
        if self.created_at is None:
            self.created_at = datetime.utcnow()

class MedicalAgentPlanner:
    """
    Main planner model that manages patient subagents and orchestrates the system.
    Handles the four main actions:
    1. Create patient subagent when new patient data arrives
    2. Monitor patient agents
    3. Process notifications from patient agents
    4. Delete patient subagent after notification
    """
    
    def __init__(self):
        self.active_agents: Dict[str, PatientAgent] = {}
        self.action_queue: List[PlannerAction] = []
        self.is_running = False
        self.monitor_task: Optional[asyncio.Task] = None
        
    async def start(self):
        """Start the planner and begin monitoring"""
        if self.is_running:
            logger.warning("Planner is already running")
            return
            
        self.is_running = True
        logger.info("Starting Medical Agent Planner")
        
        # Start monitoring task
        self.monitor_task = asyncio.create_task(self._monitor_loop())
        
        # Process any pending actions
        await self._process_pending_actions()
        
    async def stop(self):
        """Stop the planner and clean up resources"""
        if not self.is_running:
            return
            
        logger.info("Stopping Medical Agent Planner")
        self.is_running = False
        
        # Cancel monitor task
        if self.monitor_task:
            self.monitor_task.cancel()
            try:
                await self.monitor_task
            except asyncio.CancelledError:
                pass
        
        # Terminate all active agents
        for agent in self.active_agents.values():
            await agent.terminate()
        
        self.active_agents.clear()
        logger.info("Planner stopped successfully")
    
    async def handle_new_patient_data(self, patient_id: str, report_data: Dict):
        """
        Handle new patient data from database.
        This is the main entry point when new patient data arrives.
        """
        logger.info(f"Handling new patient data for patient {patient_id}")
        
        # Create action to create patient agent
        action = PlannerAction(
            action_type=ActionType.CREATE_PATIENT_AGENT,
            patient_id=patient_id,
            data={"report_data": report_data},
            priority=1
        )
        
        await self._add_action(action)
        
    async def _add_action(self, action: PlannerAction):
        """Add action to the queue"""
        self.action_queue.append(action)
        self.action_queue.sort(key=lambda x: (x.priority, x.created_at))
        logger.debug(f"Added action {action.action_type.value} for patient {action.patient_id}")
    
    async def _process_pending_actions(self):
        """Process all pending actions in the queue"""
        while self.action_queue and self.is_running:
            action = self.action_queue.pop(0)
            await self._execute_action(action)
    
    async def _execute_action(self, action: PlannerAction):
        """Execute a specific action"""
        try:
            if action.action_type == ActionType.CREATE_PATIENT_AGENT:
                await self._create_patient_agent(action)
            elif action.action_type == ActionType.DELETE_PATIENT_AGENT:
                await self._delete_patient_agent(action)
            elif action.action_type == ActionType.PROCESS_NOTIFICATION:
                await self._process_notification(action)
            elif action.action_type == ActionType.MONITOR_AGENTS:
                await self._monitor_agents(action)
        except Exception as e:
            logger.error(f"Error executing action {action.action_type.value}: {e}")
    
    async def _create_patient_agent(self, action: PlannerAction):
        """Create a new patient subagent"""
        patient_id = action.patient_id
        
        # Check if agent already exists
        if patient_id in self.active_agents:
            logger.warning(f"Patient agent for {patient_id} already exists")
            return
        
        # Check agent limit
        if len(self.active_agents) >= settings.MAX_PATIENT_AGENTS:
            logger.error(f"Maximum number of patient agents ({settings.MAX_PATIENT_AGENTS}) reached")
            return
        
        try:
            # Create new patient agent
            agent = PatientAgent(patient_id)
            await agent.initialize()
            
            # Store agent
            self.active_agents[patient_id] = agent
            
            # Create agent session in database
            with get_session() as db:
                agent_session = AgentSession(
                    patient_id=patient_id,
                    session_type="patient_analysis",
                    status="active",
                    metadata={"created_by": "planner", "action_id": str(uuid.uuid4())}
                )
                db.add(agent_session)
                db.commit()
                
                # Start agent processing
                await agent.process_medical_data(action.data.get("report_data", {}))
            
            logger.info(f"Created patient agent for patient {patient_id}")
            
        except Exception as e:
            logger.error(f"Failed to create patient agent for {patient_id}: {e}")
    
    async def _delete_patient_agent(self, action: PlannerAction):
        """Delete a patient subagent"""
        patient_id = action.patient_id
        
        if patient_id not in self.active_agents:
            logger.warning(f"No active agent found for patient {patient_id}")
            return
        
        try:
            # Terminate the agent
            agent = self.active_agents[patient_id]
            await agent.terminate()
            
            # Remove from active agents
            del self.active_agents[patient_id]
            
            # Update agent session in database
            with get_session() as db:
                agent_session = db.query(AgentSession).filter(
                    AgentSession.patient_id == patient_id,
                    AgentSession.status == "active"
                ).first()
                
                if agent_session:
                    agent_session.status = "terminated"
                    agent_session.terminated_at = datetime.utcnow()
                    db.commit()
            
            logger.info(f"Deleted patient agent for patient {patient_id}")
            
        except Exception as e:
            logger.error(f"Failed to delete patient agent for {patient_id}: {e}")
    
    async def _process_notification(self, action: PlannerAction):
        """Process notification from a patient agent"""
        patient_id = action.patient_id
        notification_data = action.data
        
        logger.info(f"Processing notification for patient {patient_id}: {notification_data}")
        
        # Create notification record in database
        with get_session() as db:
            agent_session = db.query(AgentSession).filter(
                AgentSession.patient_id == patient_id,
                AgentSession.status == "active"
            ).first()
            
            if agent_session:
                notification = Notification(
                    agent_session_id=agent_session.id,
                    notification_type=notification_data.get("type", "unknown"),
                    message=notification_data.get("message", ""),
                    data=notification_data.get("data", {}),
                    status="sent"
                )
                db.add(notification)
                db.commit()
        
        # Schedule agent deletion after notification
        delete_action = PlannerAction(
            action_type=ActionType.DELETE_PATIENT_AGENT,
            patient_id=patient_id,
            priority=2
        )
        await self._add_action(delete_action)
    
    async def _monitor_agents(self, action: PlannerAction):
        """Monitor active agents for timeouts and health"""
        current_time = datetime.utcnow()
        timeout_threshold = timedelta(seconds=settings.AGENT_TIMEOUT)
        
        agents_to_remove = []
        
        for patient_id, agent in self.active_agents.items():
            # Check if agent has timed out
            if current_time - agent.created_at > timeout_threshold:
                logger.warning(f"Agent for patient {patient_id} has timed out")
                agents_to_remove.append(patient_id)
            # Check agent health
            elif not await agent.is_healthy():
                logger.warning(f"Agent for patient {patient_id} is unhealthy")
                agents_to_remove.append(patient_id)
        
        # Remove timed out or unhealthy agents
        for patient_id in agents_to_remove:
            delete_action = PlannerAction(
                action_type=ActionType.DELETE_PATIENT_AGENT,
                patient_id=patient_id,
                priority=1
            )
            await self._add_action(delete_action)
    
    async def _monitor_loop(self):
        """Main monitoring loop"""
        while self.is_running:
            try:
                # Process pending actions
                await self._process_pending_actions()
                
                # Schedule monitoring action
                monitor_action = PlannerAction(
                    action_type=ActionType.MONITOR_AGENTS,
                    patient_id="system",
                    priority=5
                )
                await self._add_action(monitor_action)
                
                # Wait before next iteration
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in monitor loop: {e}")
                await asyncio.sleep(5)  # Wait before retrying
    
    def get_status(self) -> Dict:
        """Get current planner status"""
        return {
            "is_running": self.is_running,
            "active_agents": len(self.active_agents),
            "pending_actions": len(self.action_queue),
            "agent_list": list(self.active_agents.keys())
        }
