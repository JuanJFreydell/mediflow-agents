/**
 * Medical AI Agent Dashboard
 * Real-time visualization of agent activities and system status
 */

class MedicalAgentDashboard {
    constructor() {
        this.wsConnection = null;
        this.updateInterval = 5000; // 5 seconds
        this.maxTimelineItems = 50;
        this.agentFlowSteps = [
            { id: 'data-received', title: 'New Data Received', description: 'Patient medical data entered into system' },
            { id: 'subagent-created', title: 'Subagent Created', description: 'Patient-specific subagent initialized' },
            { id: 'data-validation', title: 'Data Validation', description: 'Medical data validated and standardized' },
            { id: 'test-analysis', title: 'Test Analysis', description: 'Analyzing need for additional tests' },
            { id: 'ai-diagnosis', title: 'AI Diagnosis', description: 'Running comprehensive medical analysis' },
            { id: 'notifications-sent', title: 'Notifications Sent', description: 'Medical team notified of results' }
        ];
        
        this.init();
    }
    
    init() {
        this.setupEventListeners();
        this.initializeWebSocket();
        this.startPeriodicUpdates();
        this.renderAgentFlow();
        
        // Initial data load
        this.updateSystemStatus();
        this.updateActiveAgents();
        this.updateActivityTimeline();
        
        console.log('Medical Agent Dashboard initialized');
    }
    
    setupEventListeners() {
        // Control buttons
        document.getElementById('refreshBtn')?.addEventListener('click', () => this.refreshAll());
        document.getElementById('createTestPatientBtn')?.addEventListener('click', () => this.createTestPatient());
        document.getElementById('triggerTestBtn')?.addEventListener('click', () => this.triggerTestProcessing());
        document.getElementById('clearTimelineBtn')?.addEventListener('click', () => this.clearTimeline());
        
        // Auto-refresh toggle
        document.getElementById('autoRefreshToggle')?.addEventListener('change', (e) => {
            if (e.target.checked) {
                this.startPeriodicUpdates();
            } else {
                this.stopPeriodicUpdates();
            }
        });
    }
    
    initializeWebSocket() {
        // WebSocket connection for real-time updates
        try {
            const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
            const wsUrl = `${protocol}//${window.location.host}/ws/dashboard`;
            
            this.wsConnection = new WebSocket(wsUrl);
            
            this.wsConnection.onopen = () => {
                console.log('WebSocket connection established');
                this.showMessage('Connected to real-time updates', 'success');
            };
            
            this.wsConnection.onmessage = (event) => {
                const data = JSON.parse(event.data);
                this.handleWebSocketMessage(data);
            };
            
            this.wsConnection.onclose = () => {
                console.log('WebSocket connection closed');
                this.showMessage('Real-time updates disconnected', 'error');
                // Attempt to reconnect after 5 seconds
                setTimeout(() => this.initializeWebSocket(), 5000);
            };
            
            this.wsConnection.onerror = (error) => {
                console.error('WebSocket error:', error);
            };
        } catch (error) {
            console.warn('WebSocket not supported, using polling instead');
        }
    }
    
    handleWebSocketMessage(data) {
        switch (data.type) {
            case 'agent_created':
                this.addTimelineItem('Agent Created', `New subagent created for patient ${data.patient_id}`, 'success');
                this.updateActiveAgents();
                this.updateAgentFlowStep('subagent-created', 'active');
                break;
                
            case 'data_processed':
                this.addTimelineItem('Data Processed', `Medical data processed for patient ${data.patient_id}`, 'info');
                this.updateAgentFlowStep('data-validation', 'completed');
                this.updateAgentFlowStep('test-analysis', 'active');
                break;
                
            case 'diagnosis_complete':
                this.addTimelineItem('Diagnosis Complete', `AI analysis completed for patient ${data.patient_id}`, 'success');
                this.updateAgentFlowStep('ai-diagnosis', 'completed');
                this.updateAgentFlowStep('notifications-sent', 'active');
                break;
                
            case 'notification_sent':
                this.addTimelineItem('Notification Sent', `${data.notification_type} sent for patient ${data.patient_id}`, 'info');
                this.updateAgentFlowStep('notifications-sent', 'completed');
                break;
                
            case 'agent_terminated':
                this.addTimelineItem('Agent Terminated', `Subagent for patient ${data.patient_id} completed work`, 'warning');
                this.updateActiveAgents();
                break;
                
            case 'system_status':
                this.updateSystemStatus(data.status);
                break;
                
            default:
                console.log('Unknown WebSocket message type:', data.type);
        }
    }
    
    startPeriodicUpdates() {
        if (this.updateTimer) {
            clearInterval(this.updateTimer);
        }
        
        this.updateTimer = setInterval(() => {
            this.updateSystemStatus();
            this.updateActiveAgents();
        }, this.updateInterval);
    }
    
    stopPeriodicUpdates() {
        if (this.updateTimer) {
            clearInterval(this.updateTimer);
            this.updateTimer = null;
        }
    }
    
    async updateSystemStatus() {
        try {
            const response = await fetch('/api/v1/planner/status');
            const data = await response.json();
            
            const statusContainer = document.getElementById('systemStatus');
            if (!statusContainer) return;
            
            statusContainer.innerHTML = `
                <div class=\"status-item\">
                    <span class=\"status-label\">System Status</span>
                    <span class=\"status-value ${data.is_running ? 'status-running' : 'status-inactive'}\">
                        ${data.is_running ? 'Running' : 'Inactive'}
                    </span>
                </div>
                <div class=\"status-item\">
                    <span class=\"status-label\">Active Agents</span>
                    <span class=\"status-value status-running\">${data.active_agents || 0}</span>
                </div>
                <div class=\"status-item\">
                    <span class=\"status-label\">Pending Actions</span>
                    <span class=\"status-value ${data.pending_actions > 0 ? 'status-pending' : 'status-running'}\">
                        ${data.pending_actions || 0}
                    </span>
                </div>
                <div class=\"status-item\">
                    <span class=\"status-label\">Last Updated</span>
                    <span class=\"status-value status-running\">${new Date().toLocaleTimeString()}</span>
                </div>
            `;
        } catch (error) {
            console.error('Error updating system status:', error);
            this.showMessage('Failed to update system status', 'error');
        }
    }
    
    async updateActiveAgents() {
        try {
            const response = await fetch('/api/v1/planner/agents');
            const agents = await response.json();
            
            const agentsContainer = document.getElementById('activeAgents');
            if (!agentsContainer) return;
            
            if (agents.length === 0) {
                agentsContainer.innerHTML = '<p class=\"text-center text-muted\">No active agents</p>';
                return;
            }
            
            agentsContainer.innerHTML = agents.map(agent => `
                <div class=\"agent-card\" data-agent-id=\"${agent.agent_id}\">
                    <div class=\"agent-header\">
                        <span class=\"agent-id\">Patient: ${agent.patient_id.substring(0, 8)}...</span>
                        <span class=\"agent-status-badge ${this.getStatusClass(agent.status)}\">${agent.status}</span>
                    </div>
                    <div class=\"agent-info\">
                        <small class=\"text-muted\">Created: ${new Date(agent.created_at).toLocaleTimeString()}</small>
                        <div class=\"agent-tools\">
                            ${this.renderToolStatuses(agent.tools_status)}
                        </div>
                    </div>
                </div>
            `).join('');
        } catch (error) {
            console.error('Error updating active agents:', error);
            this.showMessage('Failed to update active agents', 'error');
        }
    }
    
    renderToolStatuses(toolsStatus) {
        if (!toolsStatus) return '<div class=\"text-muted\">No tool status available</div>';
        
        const tools = [
            { key: 'test_tools', name: 'Tests' },
            { key: 'diagnose_tool', name: 'Diagnosis' },
            { key: 'notification_tool', name: 'Notify' },
            { key: 'database_tool', name: 'Database' }
        ];
        
        return tools.map(tool => {
            const status = toolsStatus[tool.key]?.status || 'inactive';
            return `<div class=\"tool-status tool-${status}\">${tool.name}</div>`;
        }).join('');
    }
    
    getStatusClass(status) {
        const statusMap = {
            'active': 'status-running',
            'processing': 'status-pending',
            'completed': 'status-running',
            'error': 'status-error',
            'inactive': 'status-inactive'
        };
        return statusMap[status] || 'status-inactive';
    }
    
    renderAgentFlow() {
        const flowContainer = document.getElementById('agentFlow');
        if (!flowContainer) return;
        
        flowContainer.innerHTML = this.agentFlowSteps.map((step, index) => `
            <div class=\"flow-step\" id=\"flow-${step.id}\" data-step=\"${step.id}\">
                <div class=\"step-number\">${index + 1}</div>
                <div class=\"step-content\">
                    <div class=\"step-title\">${step.title}</div>
                    <div class=\"step-description\">${step.description}</div>
                </div>
                <div class=\"step-status status-pending\">Pending</div>
            </div>
        `).join('');
    }
    
    updateAgentFlowStep(stepId, status) {
        const stepElement = document.getElementById(`flow-${stepId}`);
        if (!stepElement) return;
        
        const statusElement = stepElement.querySelector('.step-status');
        const statusClasses = ['status-pending', 'status-running', 'status-completed'];
        
        statusElement.classList.remove(...statusClasses);
        stepElement.classList.remove('active');
        
        switch (status) {
            case 'active':
                statusElement.classList.add('status-running');
                statusElement.textContent = 'Active';
                stepElement.classList.add('active');
                break;
            case 'completed':
                statusElement.classList.add('status-running');
                statusElement.textContent = 'Completed';
                break;
            default:
                statusElement.classList.add('status-pending');
                statusElement.textContent = 'Pending';
        }
    }
    
    async updateActivityTimeline() {
        try {
            const response = await fetch('/api/v1/dashboard/activity');
            const activities = await response.json();
            
            const timelineContainer = document.getElementById('activityTimeline');
            if (!timelineContainer) return;
            
            if (activities.length === 0) {
                timelineContainer.innerHTML = '<p class=\"text-center text-muted\">No recent activity</p>';
                return;
            }
            
            timelineContainer.innerHTML = activities.slice(0, this.maxTimelineItems).map(activity => `
                <div class=\"timeline-item\">
                    <div class=\"timeline-time\">${new Date(activity.timestamp).toLocaleString()}</div>
                    <div class=\"timeline-event\">${activity.event}</div>
                    <div class=\"timeline-details\">${activity.details}</div>
                </div>
            `).join('');
        } catch (error) {
            console.error('Error updating activity timeline:', error);
            // Don't show error for timeline as it's not critical
        }
    }
    
    addTimelineItem(event, details, type = 'info') {
        const timelineContainer = document.getElementById('activityTimeline');
        if (!timelineContainer) return;
        
        const newItem = document.createElement('div');
        newItem.className = 'timeline-item';
        newItem.innerHTML = `
            <div class=\"timeline-time\">${new Date().toLocaleString()}</div>
            <div class=\"timeline-event\">${event}</div>
            <div class=\"timeline-details\">${details}</div>
        `;
        
        // Add to beginning of timeline
        const firstChild = timelineContainer.firstChild;
        if (firstChild) {
            timelineContainer.insertBefore(newItem, firstChild);
        } else {
            timelineContainer.appendChild(newItem);
        }
        
        // Remove old items if we exceed max
        const items = timelineContainer.children;
        if (items.length > this.maxTimelineItems) {
            timelineContainer.removeChild(items[items.length - 1]);
        }
        
        // Animate new item
        newItem.style.opacity = '0';
        newItem.style.transform = 'translateX(-20px)';
        setTimeout(() => {
            newItem.style.transition = 'all 0.3s ease';
            newItem.style.opacity = '1';
            newItem.style.transform = 'translateX(0)';
        }, 100);
    }
    
    async createTestPatient() {
        const button = document.getElementById('createTestPatientBtn');
        const originalText = button.textContent;
        button.textContent = 'Creating...';
        button.disabled = true;
        
        try {
            const response = await fetch('/api/v1/patients', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    name: `Test Patient ${Date.now()}`,
                    date_of_birth: '1990-01-01',
                    gender: 'M',
                    contact_info: { email: 'test@example.com' }
                })
            });
            
            const result = await response.json();
            
            if (response.ok) {
                this.showMessage(`Test patient created: ${result.id.substring(0, 8)}...`, 'success');
                this.addTimelineItem('Test Patient Created', `Patient ID: ${result.id}`, 'success');
                this.updateAgentFlowStep('data-received', 'completed');
                this.updateAgentFlowStep('subagent-created', 'active');
            } else {
                this.showMessage(`Failed to create test patient: ${result.detail || 'Unknown error'}`, 'error');
            }
        } catch (error) {
            console.error('Error creating test patient:', error);
            this.showMessage('Network error creating test patient', 'error');
        } finally {
            button.textContent = originalText;
            button.disabled = false;
        }
    }
    
    async triggerTestProcessing() {
        const button = document.getElementById('triggerTestBtn');
        const originalText = button.textContent;
        button.textContent = 'Processing...';
        button.disabled = true;
        
        try {
            const response = await fetch('/api/v1/test/trigger-processing', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                }
            });
            
            const result = await response.json();
            
            if (response.ok) {
                this.showMessage('Test processing triggered successfully', 'success');
                this.addTimelineItem('Test Processing Started', `Patient: ${result.patient_id.substring(0, 8)}...`, 'info');
                this.resetAgentFlow();
                this.simulateProcessingFlow();
            } else {
                this.showMessage('Failed to trigger test processing', 'error');
            }
        } catch (error) {
            console.error('Error triggering test processing:', error);
            this.showMessage('Network error triggering test processing', 'error');
        } finally {
            button.textContent = originalText;
            button.disabled = false;
        }
    }
    
    simulateProcessingFlow() {
        // Simulate the processing flow for demonstration
        const steps = ['data-received', 'subagent-created', 'data-validation', 'test-analysis', 'ai-diagnosis', 'notifications-sent'];
        
        steps.forEach((step, index) => {
            setTimeout(() => {
                this.updateAgentFlowStep(step, index === steps.length - 1 ? 'completed' : 'active');
                if (index > 0) {
                    this.updateAgentFlowStep(steps[index - 1], 'completed');
                }
            }, (index + 1) * 2000);
        });
    }
    
    resetAgentFlow() {
        this.agentFlowSteps.forEach(step => {
            this.updateAgentFlowStep(step.id, 'pending');
        });
    }
    
    clearTimeline() {
        const timelineContainer = document.getElementById('activityTimeline');
        if (timelineContainer) {
            timelineContainer.innerHTML = '<p class=\"text-center text-muted\">Timeline cleared</p>';
        }
        this.showMessage('Activity timeline cleared', 'success');
    }
    
    refreshAll() {
        this.updateSystemStatus();
        this.updateActiveAgents();
        this.updateActivityTimeline();
        this.resetAgentFlow();
        this.showMessage('Dashboard refreshed', 'success');
    }
    
    showMessage(message, type = 'info') {
        // Create message element
        const messageDiv = document.createElement('div');
        messageDiv.className = `message message-${type}`;
        messageDiv.textContent = message;
        
        // Add to page
        const container = document.querySelector('.container');
        container.insertBefore(messageDiv, container.firstChild);
        
        // Remove after 5 seconds
        setTimeout(() => {
            if (messageDiv.parentNode) {
                messageDiv.parentNode.removeChild(messageDiv);
            }
        }, 5000);
    }
    
    // Cleanup when page is unloaded
    destroy() {
        if (this.wsConnection) {
            this.wsConnection.close();
        }
        if (this.updateTimer) {
            clearInterval(this.updateTimer);
        }
    }
}

// Initialize dashboard when page loads
document.addEventListener('DOMContentLoaded', () => {
    window.medicalDashboard = new MedicalAgentDashboard();
});

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    if (window.medicalDashboard) {
        window.medicalDashboard.destroy();
    }
});