"""
Notification module - sends alerts via email, webhook, SMS, WhatsApp.
For demo purposes, notifications are simulated unless configured in config.yaml.
"""

import smtplib
import requests
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, Optional
import logging

logger = logging.getLogger("fireguard")


class NotificationSender:
    """Send notifications for verified fire incidents."""
    
    def __init__(self, config: Dict):
        """
        Initialize notification sender.
        
        Args:
            config: Configuration dict with notification settings
        """
        self.config = config
        self.notification_config = config.get("notifications", {})
    
    def send_alert(self, incident: Dict, camera: Dict) -> bool:
        """
        Send alert via all enabled notification channels.
        
        Args:
            incident: Incident dict with verification details
            camera: Camera configuration
            
        Returns:
            True if any notification sent successfully
        """
        success = False
        
        # Email
        if self.notification_config.get("email", {}).get("enabled", False):
            if self._send_email(incident, camera):
                success = True
        
        # Webhook
        if self.notification_config.get("webhook", {}).get("enabled", False):
            if self._send_webhook(incident, camera):
                success = True
        
        return success
    
    def _send_email(self, incident: Dict, camera: Dict) -> bool:
        """Send email alert."""
        try:
            email_config = self.notification_config["email"]
            
            smtp_server = email_config["smtp_server"]
            smtp_port = email_config["smtp_port"]
            sender_email = email_config["sender_email"]
            sender_password = email_config["sender_password"]
            recipients = email_config["recipients"]
            
            # Create message
            msg = MIMEMultipart()
            msg["From"] = sender_email
            msg["To"] = ", ".join(recipients)
            msg["Subject"] = f"🔥 FIRE ALERT - {camera['name']} - {incident['severity']} SEVERITY"
            
            # Body
            body = f"""
FIRE ALERT - {incident['severity']} SEVERITY

Camera: {camera['name']}
Location: {camera['lat']:.4f}, {camera['lon']:.4f}

Incident Details:
- Type: {incident['cls_name']}
- Confidence: {incident['confidence']:.2%}
- Time to Verify: {incident['time_to_verify_s']:.1f}s
- Bearing: {incident['bearing']:.1f}°
- Estimated Range: {incident['range_min']:.0f}-{incident['range_max']:.0f}m
- Center: [{incident['center'][0]:.4f}, {incident['center'][1]:.4f}]

Alert Message:
{incident['alert_en']}

Urdu Alert:
{incident['alert_ur']}

This is an automated alert from FireGuard AI.
"""
            
            msg.attach(MIMEText(body, "plain"))
            
            # Send
            with smtplib.SMTP(smtp_server, smtp_port) as server:
                server.starttls()
                server.login(sender_email, sender_password)
                server.sendmail(sender_email, recipients, msg.as_string())
            
            logger.info(f"Email alert sent to {recipients}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False
    
    def _send_webhook(self, incident: Dict, camera: Dict) -> bool:
        """Send webhook alert."""
        try:
            webhook_config = self.notification_config["webhook"]
            
            url = webhook_config["url"]
            headers = webhook_config.get("headers", {})
            
            # Payload
            payload = {
                "incident_id": incident.get("id"),
                "camera_id": camera["id"],
                "camera_name": camera["name"],
                "severity": incident["severity"],
                "cls_name": incident["cls_name"],
                "confidence": incident["confidence"],
                "time_to_verify_s": incident["time_to_verify_s"],
                "location": {
                    "camera_lat": camera["lat"],
                    "camera_lon": camera["lon"],
                    "bearing": incident["bearing"],
                    "range_min": incident["range_min"],
                    "range_max": incident["range_max"],
                    "center": incident["center"]
                },
                "alert_en": incident["alert_en"],
                "alert_ur": incident["alert_ur"],
                "timestamp": incident.get("verified_ts")
            }
            
            # Send
            response = requests.post(url, json=payload, headers=headers, timeout=10)
            response.raise_for_status()
            
            logger.info(f"Webhook sent to {url} - Status: {response.status_code}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send webhook: {e}")
            return False
    
    def send_sms(self, phone: str, message: str) -> bool:
        """
        Send SMS alert (requires SMS service integration).
        This is a placeholder - integrate with Twilio, etc.
        """
        logger.info(f"[SIMULATED] SMS to {phone}: {message}")
        # TODO: Integrate with SMS service (Twilio, etc.)
        return True
    
    def send_whatsapp(self, phone: str, message: str) -> bool:
        """
        Send WhatsApp alert (requires WhatsApp Business API integration).
        This is a placeholder - integrate with Twilio/WhatsApp API.
        """
        logger.info(f"[SIMULATED] WhatsApp to {phone}: {message}")
        # TODO: Integrate with WhatsApp Business API
        return True
