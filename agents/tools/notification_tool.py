"""
Notification Tool - Tool 3 of 4

This tool handles all patient-related notifications including emails and messages.
Supports multiple notification channels with structured templates and delivery tracking.

PROMPT SYSTEM:
The tool uses contextual prompts for:
- Medical communication templates
- Urgency-based messaging
- Patient-appropriate language
- Healthcare provider notifications
- Emergency alerting protocols
"""

import asyncio
import logging
import smtplib
from datetime import datetime
from typing import Dict, List, Any, Optional, Callable
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import uuid
import json

logger = logging.getLogger(__name__)

class NotificationTool:
    """
    Comprehensive notification system for patient communication
    
    Features:
    - Email notifications (SMTP)
    - SMS/Message notifications
    - In-app notifications
    - Emergency alerts
    - Delivery tracking
    - Template management
    - Multi-language support
    """
    
    def __init__(self, patient_id: str, callback: Optional[Callable] = None):
        self.patient_id = patient_id
        self.status = "ready"
        self.callback = callback
        self.sent_notifications = []
        self.failed_notifications = []
        
        # Notification templates
        self.email_templates = self._create_email_templates()
        self.message_templates = self._create_message_templates()
        self.urgency_prompts = self._create_urgency_prompts()
        
        # Configuration (in production, these would come from config)
        self.smtp_config = {
            "server": "smtp.gmail.com",
            "port": 587,
            "username": "medical.system@hospital.com",
            "password": "app_password",  # Use app password or OAuth
            "use_tls": True
        }
        
        logger.info(f"Notification Tool initialized for patient {patient_id}")
    
    def build_email(self, patient_name: str, result: str) -> str:
        """
        Build email content based on result analysis
        """
        if "<need further help>" in result:
            return f"""
        Subject: Important Health Notice - {patient_name}
        
        Dear {patient_name},
        
        Our system indicates that your results require further medical evaluation.
        Please contact your doctor as soon as possible for professional assistance.
        
        Best regards,
        Medical AI System
        """
        elif "<need further test>" in result:
            # 假设 result 里会写明测试名字
            test_needed = result.replace("<need further test>", "").strip()
            return f"""
        Subject: Additional Test Required - {patient_name}
        
        Dear {patient_name},
        
        To complete your health assessment, you need the following test:
        {test_needed}
        
        Please schedule this test with your healthcare provider.
        
        Best regards,
        Medical AI System
        """
        else:
            # 默认是可以解释的问题结果
            return f"""
        Subject: Test Result Update - {patient_name}
        
        Dear {patient_name},
        
        Your recent medical test indicates the following:
        {result}
        
        Please follow the recommended next steps from your doctor.
        
        Best regards,
        Medical AI System
        """
    
    def _create_email_templates(self) -> Dict[str, str]:
        """
        Legacy email templates (keeping for compatibility)
        """
        return {
            "test_results_ready": """
            Subject: Medical Test Results Available - Patient {patient_name}
            
            Dear Dr. {provider_name},
            
            Medical test results are now available for your patient:
            
            Patient: {patient_name} (ID: {patient_id})
            Test Type: {test_type}
            Date Completed: {completion_date}
            Urgency: {urgency_level}
            
            {results_summary}
            
            {action_required}
            
            Please review the complete results in the patient portal at your earliest convenience.
            
            Best regards,
            Medical AI Analysis System
            
            ---
            This is an automated notification. Please do not reply to this email.
            For urgent matters, contact the on-call physician at [EMERGENCY_NUMBER].
            """,
            
            "diagnosis_complete": """
            Subject: Diagnostic Analysis Complete - Patient {patient_name}
            
            Dear Dr. {provider_name},
            
            AI-assisted diagnostic analysis has been completed for your patient:
            
            Patient: {patient_name} (ID: {patient_id})
            Analysis Date: {analysis_date}
            Confidence Level: {confidence_level}
            
            PRIMARY FINDINGS:
            {primary_findings}
            
            DIFFERENTIAL DIAGNOSIS:
            {differential_diagnosis}
            
            RECOMMENDATIONS:
            {recommendations}
            
            RISK ASSESSMENT:
            {risk_assessment}
            
            {review_required}
            
            Complete analysis available in the patient record system.
            
            Best regards,
            Medical AI Analysis System
            """,
            
            "emergency_alert": """
            Subject: URGENT - Critical Findings - Patient {patient_name}
            
            EMERGENCY NOTIFICATION
            
            Critical findings identified for patient:
            
            Patient: {patient_name} (ID: {patient_id})
            Alert Type: {alert_type}
            Time: {alert_time}
            
            CRITICAL FINDINGS:
            {critical_findings}
            
            IMMEDIATE ACTION REQUIRED:
            {immediate_actions}
            
            Please assess this patient immediately or contact emergency services.
            
            This alert has been sent to:
            {alert_recipients}
            
            Medical AI Analysis System
            """,
            
            "patient_notification": """
            Subject: Medical Test Update - {patient_name}
            
            Dear {patient_name},
            
            We wanted to update you regarding your recent medical tests.
            
            {patient_message}
            
            Next Steps:
            {next_steps}
            
            If you have any questions or concerns, please contact your healthcare provider:
            Dr. {provider_name}
            Phone: {provider_phone}
            
            Thank you for your attention to your health.
            
            Best regards,
            {healthcare_facility}
            """,
            
            "test_scheduled": """
            Subject: Medical Test Scheduled - {patient_name}
            
            Dear {patient_name},
            
            A medical test has been scheduled for you:
            
            Test Type: {test_type}
            Date: {test_date}
            Time: {test_time}
            Location: {test_location}
            
            PREPARATION INSTRUCTIONS:
            {preparation_instructions}
            
            IMPORTANT NOTES:
            {important_notes}
            
            Please arrive 15 minutes early for check-in.
            
            If you need to reschedule, please call: {scheduling_phone}
            
            Best regards,
            {healthcare_facility}
            """
        }
    
    def _create_message_templates(self) -> Dict[str, str]:
        """
        SMS/Message templates for quick notifications
        """
        return {
            "test_ready": "Your test results are ready. Please contact Dr. {provider} at {phone} to discuss. - {facility}",
            
            "appointment_reminder": "Reminder: You have a {test_type} scheduled for {date} at {time}. Location: {location}. Questions? Call {phone}",
            
            "emergency_alert": "URGENT: Please contact your doctor immediately or go to the emergency room. This is regarding your recent test results. Dr. {provider}: {phone}",
            
            "medication_reminder": "Reminder: Time to take your {medication}. Next dose: {next_dose}. Questions? Contact Dr. {provider}",
            
            "follow_up_needed": "Your recent test results require follow-up. Please schedule an appointment with Dr. {provider} within {timeframe}. Call: {phone}"
        }
    
    def _create_urgency_prompts(self) -> Dict[str, Dict]:
        """
        Urgency-based communication prompts and protocols
        """
        return {
            "critical": {
                "priority": 1,
                "delivery_time": "immediate",
                "channels": ["email", "sms", "phone"],
                "follow_up_required": True,
                "escalation_time": 15,  # minutes
                "language_tone": "urgent_professional",
                "prompt": """
                CRITICAL MEDICAL ALERT COMMUNICATION:
                - Use clear, direct language
                - Specify immediate actions required
                - Include emergency contact information
                - Mark as high priority/urgent
                - Request immediate acknowledgment
                - Provide specific timeline for response
                """
            },
            "high": {
                "priority": 2,
                "delivery_time": "within_1_hour",
                "channels": ["email", "sms"],
                "follow_up_required": True,
                "escalation_time": 60,  # minutes
                "language_tone": "professional_urgent",
                "prompt": """
                HIGH PRIORITY MEDICAL COMMUNICATION:
                - Use professional medical terminology
                - Clearly state the urgency level
                - Provide specific recommendations
                - Include appropriate timeframes
                - Request timely response
                """
            },
            "moderate": {
                "priority": 3,
                "delivery_time": "within_4_hours",
                "channels": ["email"],
                "follow_up_required": False,
                "escalation_time": 240,  # minutes
                "language_tone": "professional_standard",
                "prompt": """
                STANDARD MEDICAL COMMUNICATION:
                - Use clear, professional language
                - Provide complete information
                - Include appropriate context
                - Standard response timeframes
                """
            },
            "low": {
                "priority": 4,
                "delivery_time": "next_business_day",
                "channels": ["email"],
                "follow_up_required": False,
                "escalation_time": None,
                "language_tone": "professional_informative",
                "prompt": """
                ROUTINE MEDICAL COMMUNICATION:
                - Use standard professional format
                - Provide comprehensive information
                - Include educational content if appropriate
                - No immediate response required
                """
            }
        }
    
    async def send_notification(
        self,
        notification_type: str,
        message: str,
        data: Dict[str, Any] = None,
        urgency: str = "moderate",
        recipients: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Send a general notification
        
        Args:
            notification_type: Type of notification (test_ready, diagnosis_complete, etc.)
            message: Main message content
            data: Additional notification data
            urgency: Urgency level (critical, high, moderate, low)
            recipients: Specific recipients (defaults to patient's care team)
        
        Returns:
            Notification delivery status
        """
        try:
            notification_id = str(uuid.uuid4())
            timestamp = datetime.utcnow()
            
            # Get urgency configuration
            urgency_config = self.urgency_prompts.get(urgency, self.urgency_prompts["moderate"])
            
            # Prepare notification data
            notification_data = {
                "notification_id": notification_id,
                "patient_id": self.patient_id,
                "type": notification_type,
                "message": message,
                "urgency": urgency,
                "urgency_config": urgency_config,
                "additional_data": data or {},
                "created_at": timestamp.isoformat(),
                "status": "pending",
                "delivery_attempts": 0,
                "recipients": recipients or await self._get_default_recipients()
            }
            
            # Send via appropriate channels based on urgency
            delivery_results = []
            for channel in urgency_config["channels"]:
                if channel == "email":
                    result = await self._send_email_notification(notification_data)
                elif channel == "sms":
                    result = await self._send_sms_notification(notification_data)
                elif channel == "phone":
                    result = await self._initiate_phone_alert(notification_data)
                
                delivery_results.append(result)
            
            # Update notification status
            success_count = sum(1 for result in delivery_results if result.get("success"))
            notification_data["status"] = "delivered" if success_count > 0 else "failed"
            notification_data["delivery_results"] = delivery_results
            
            # Store notification
            if notification_data["status"] == "delivered":
                self.sent_notifications.append(notification_data)
            else:
                self.failed_notifications.append(notification_data)
            
            # Send callback if configured
            if self.callback:
                await self.callback(
                    self.patient_id,
                    notification_type,
                    message,
                    notification_data["additional_data"]
                )
            
            logger.info(f"Notification sent for patient {self.patient_id}: {notification_id}")
            
            return {
                "success": notification_data["status"] == "delivered",
                "notification_id": notification_id,
                "delivery_results": delivery_results,
                "channels_used": urgency_config["channels"]
            }
            
        except Exception as e:
            logger.error(f"Failed to send notification for patient {self.patient_id}: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Notification delivery failed"
            }
    
    async def send_result_email_notification(
        self,
        patient_name: str,
        result: str,
        recipient_email: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Send email notification using the new build_email function
        """
        try:
            # Generate email content using build_email
            email_content = self.build_email(patient_name, result)
            
            # Extract subject from email content
            lines = email_content.strip().split('\n')
            subject_line = lines[0] if lines[0].startswith('Subject:') else "Medical Notification"
            subject = subject_line.replace('Subject:', '').strip()
            
            # Get email body (everything after subject)
            body_lines = [line for line in lines[1:] if line.strip()]
            body = '\n'.join(body_lines).strip()
            
            # Get recipient email
            if not recipient_email:
                recipient_email = await self._get_patient_email()
            
            # Create email
            msg = MIMEMultipart()
            msg['From'] = self.smtp_config["username"]
            msg['To'] = recipient_email
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email
            result = await self._send_email(msg, recipient_email)
            
            # Log notification
            notification_data = {
                "notification_id": str(uuid.uuid4()),
                "patient_id": self.patient_id,
                "type": "result_email",
                "patient_name": patient_name,
                "result_content": result,
                "recipient": recipient_email,
                "created_at": datetime.utcnow().isoformat(),
                "status": "delivered" if result.get("success") else "failed"
            }
            
            if result.get("success"):
                self.sent_notifications.append(notification_data)
            else:
                self.failed_notifications.append(notification_data)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to send result email notification: {e}")
            return {
                "success": False,
                "error": str(e),
                "channel": "email"
            }
    
    async def send_email_notification(
        self,
        recipient_type: str,
        subject: str,
        content: str,
        template_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Send email notification using templates
        
        Args:
            recipient_type: Type of recipient (healthcare_provider, patient, emergency_contact)
            subject: Email subject
            content: Email content or template name
            template_data: Data for template rendering
        
        Returns:
            Email delivery status
        """
        try:
            # Check if content is a template name
            if content in self.email_templates:
                template = self.email_templates[content]
                if template_data:
                    content = template.format(**template_data)
                else:
                    content = template
            
            # Get recipient email
            recipient_email = await self._get_recipient_email(recipient_type)
            
            # Create email
            msg = MIMEMultipart()
            msg['From'] = self.smtp_config["username"]
            msg['To'] = recipient_email
            msg['Subject'] = subject
            
            msg.attach(MIMEText(content, 'plain'))
            
            # Send email
            result = await self._send_email(msg, recipient_email)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to send email notification: {e}")
            return {
                "success": False,
                "error": str(e),
                "channel": "email"
            }
    
    async def send_message_notification(
        self,
        recipient_type: str,
        message: str,
        template_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Send SMS/message notification
        
        Args:
            recipient_type: Type of recipient
            message: Message content or template name
            template_data: Data for template rendering
        
        Returns:
            Message delivery status
        """
        try:
            # Check if message is a template name
            if message in self.message_templates:
                template = self.message_templates[message]
                if template_data:
                    message = template.format(**template_data)
                else:
                    message = template
            
            # Get recipient phone number
            recipient_phone = await self._get_recipient_phone(recipient_type)
            
            # Send SMS (simulated - would integrate with SMS service)
            result = await self._send_sms(recipient_phone, message)
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to send message notification: {e}")
            return {
                "success": False,
                "error": str(e),
                "channel": "sms"
            }
    
    async def send_emergency_alert(
        self,
        alert_type: str,
        critical_findings: str,
        immediate_actions: List[str]
    ) -> Dict[str, Any]:
        """
        Send emergency alert to all relevant parties
        
        Args:
            alert_type: Type of emergency
            critical_findings: Critical medical findings
            immediate_actions: Required immediate actions
        
        Returns:
            Emergency alert delivery status
        """
        try:
            # Use critical urgency for emergency alerts
            emergency_data = {
                "alert_type": alert_type,
                "critical_findings": critical_findings,
                "immediate_actions": immediate_actions,
                "alert_time": datetime.utcnow().isoformat()
            }
            
            # Send to all emergency contacts
            emergency_recipients = await self._get_emergency_contacts()
            
            result = await self.send_notification(
                notification_type="emergency_alert",
                message=f"EMERGENCY: {alert_type} - Immediate attention required",
                data=emergency_data,
                urgency="critical",
                recipients=emergency_recipients
            )
            
            logger.critical(f"Emergency alert sent for patient {self.patient_id}: {alert_type}")
            
            return result
            
        except Exception as e:
            logger.error(f"Failed to send emergency alert for patient {self.patient_id}: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "Emergency alert failed"
            }
    
    async def _send_email_notification(self, notification_data: Dict[str, Any]) -> Dict[str, Any]:
        """Internal method to send email notifications"""
        try:
            # Format email content based on notification type
            subject = f"Medical Notification - Patient {self.patient_id}"
            content = self._format_email_content(notification_data)
            
            # Get recipients
            for recipient in notification_data["recipients"]:
                if recipient["type"] == "email":
                    msg = MIMEMultipart()
                    msg['From'] = self.smtp_config["username"]
                    msg['To'] = recipient["address"]
                    msg['Subject'] = subject
                    msg.attach(MIMEText(content, 'plain'))
                    
                    await self._send_email(msg, recipient["address"])
            
            return {
                "success": True,
                "channel": "email",
                "recipients_count": len([r for r in notification_data["recipients"] if r["type"] == "email"])
            }
            
        except Exception as e:
            return {
                "success": False,
                "channel": "email",
                "error": str(e)
            }
    
    async def _send_sms_notification(self, notification_data: Dict[str, Any]) -> Dict[str, Any]:
        """Internal method to send SMS notifications"""
        try:
            # Format SMS content
            message = self._format_sms_content(notification_data)
            
            # Send to SMS recipients
            sms_count = 0
            for recipient in notification_data["recipients"]:
                if recipient["type"] == "sms":
                    await self._send_sms(recipient["address"], message)
                    sms_count += 1
            
            return {
                "success": True,
                "channel": "sms",
                "recipients_count": sms_count
            }
            
        except Exception as e:
            return {
                "success": False,
                "channel": "sms",
                "error": str(e)
            }
    
    async def _initiate_phone_alert(self, notification_data: Dict[str, Any]) -> Dict[str, Any]:
        """Internal method to initiate phone alerts"""
        try:
            # In production, this would integrate with voice calling service
            logger.info(f"Phone alert initiated for patient {self.patient_id}")
            
            return {
                "success": True,
                "channel": "phone",
                "message": "Phone alert initiated (simulated)"
            }
            
        except Exception as e:
            return {
                "success": False,
                "channel": "phone",
                "error": str(e)
            }
    
    def _format_email_content(self, notification_data: Dict[str, Any]) -> str:
        """Format email content based on notification data"""
        content = f"""
        Medical Notification
        
        Patient ID: {self.patient_id}
        Notification Type: {notification_data['type']}
        Urgency: {notification_data['urgency'].upper()}
        Time: {notification_data['created_at']}
        
        Message:
        {notification_data['message']}
        
        Additional Information:
        {json.dumps(notification_data['additional_data'], indent=2)}
        """
        
        return content.strip()
    
    def _format_sms_content(self, notification_data: Dict[str, Any]) -> str:
        """Format SMS content (must be concise)"""
        urgency_prefix = "URGENT: " if notification_data['urgency'] in ['critical', 'high'] else ""
        
        return f"{urgency_prefix}Medical update for patient {self.patient_id}. {notification_data['message'][:100]}..."
    
    async def _send_email(self, msg: MIMEMultipart, recipient: str) -> Dict[str, Any]:
        """Send email via SMTP"""
        try:
            # In production, use actual SMTP server
            # For now, simulate email sending
            await asyncio.sleep(0.1)  # Simulate network delay
            
            logger.info(f"Email sent to {recipient}")
            
            return {
                "success": True,
                "recipient": recipient,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to send email to {recipient}: {e}")
            return {
                "success": False,
                "recipient": recipient,
                "error": str(e)
            }
    
    async def _send_sms(self, phone: str, message: str) -> Dict[str, Any]:
        """Send SMS message"""
        try:
            # In production, integrate with SMS service (Twilio, etc.)
            # For now, simulate SMS sending
            await asyncio.sleep(0.1)  # Simulate network delay
            
            logger.info(f"SMS sent to {phone}")
            
            return {
                "success": True,
                "phone": phone,
                "message_length": len(message),
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Failed to send SMS to {phone}: {e}")
            return {
                "success": False,
                "phone": phone,
                "error": str(e)
            }
    
    async def _get_default_recipients(self) -> List[Dict[str, str]]:
        """Get default recipients for patient notifications"""
        # In production, this would query the database for patient's care team
        return [
            {"type": "email", "address": "doctor@hospital.com", "role": "primary_physician"},
            {"type": "sms", "address": "+1234567890", "role": "on_call_nurse"}
        ]
    
    async def _get_patient_email(self) -> str:
        """Get patient email address"""
        # In production, this would query the database for patient contact info
        # For now, return a mock email
        return f"patient_{self.patient_id[:8]}@email.com"
    
    async def _get_recipient_email(self, recipient_type: str) -> str:
        """Get email address for recipient type"""
        # Mock implementation - would query database in production
        email_map = {
            "healthcare_provider": "doctor@hospital.com",
            "patient": await self._get_patient_email(),
            "emergency_contact": "emergency@contact.com"
        }
        return email_map.get(recipient_type, "default@hospital.com")
    
    async def _get_recipient_phone(self, recipient_type: str) -> str:
        """Get phone number for recipient type"""
        # Mock implementation - would query database in production
        phone_map = {
            "healthcare_provider": "+1234567890",
            "patient": "+0987654321",
            "emergency_contact": "+1122334455"
        }
        return phone_map.get(recipient_type, "+1234567890")
    
    async def _get_emergency_contacts(self) -> List[Dict[str, str]]:
        """Get emergency contact list"""
        return [
            {"type": "email", "address": "emergency@hospital.com", "role": "emergency_physician"},
            {"type": "sms", "address": "+1234567890", "role": "on_call_physician"},
            {"type": "phone", "address": "+1234567890", "role": "emergency_line"}
        ]
    
    def get_notification_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent notification history"""
        all_notifications = self.sent_notifications + self.failed_notifications
        all_notifications.sort(key=lambda x: x["created_at"], reverse=True)
        return all_notifications[:limit]
    
    def get_delivery_stats(self) -> Dict[str, Any]:
        """Get notification delivery statistics"""
        total_sent = len(self.sent_notifications)
        total_failed = len(self.failed_notifications)
        total_notifications = total_sent + total_failed
        
        return {
            "total_notifications": total_notifications,
            "successful_deliveries": total_sent,
            "failed_deliveries": total_failed,
            "success_rate": (total_sent / total_notifications * 100) if total_notifications > 0 else 0,
            "last_notification": self.sent_notifications[-1]["created_at"] if self.sent_notifications else None
        }
    
    def get_status(self) -> Dict[str, Any]:
        """Get tool status information"""
        return {
            "tool": "NotificationTool",
            "status": self.status,
            "patient_id": self.patient_id,
            "notifications_sent": len(self.sent_notifications),
            "notifications_failed": len(self.failed_notifications),
            "delivery_stats": self.get_delivery_stats(),
            "capabilities": [
                "email_notifications",
                "sms_messaging", 
                "emergency_alerts",
                "template_system",
                "urgency_levels",
                "delivery_tracking",
                "result_based_emails",
                "build_email_function"
            ]
        }