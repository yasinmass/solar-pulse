from twilio.rest import Client
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

TWILIO_ACCOUNT_SID = os.environ.get('TWILIO_ACCOUNT_SID', '')
TWILIO_AUTH_TOKEN = os.environ.get('TWILIO_AUTH_TOKEN', '')
TWILIO_PHONE_NUMBER = os.environ.get('TWILIO_PHONE_NUMBER', '')
RECIPIENT_PHONE_NUMBER = os.environ.get('RECIPIENT_PHONE_NUMBER', '')

last_sms_sent = {}
SMS_COOLDOWN_MINUTES = 30 


def should_send_sms(alert_type):
    """
    Check if enough time has passed since last SMS for this alert type
    """
    if alert_type not in last_sms_sent:
        return True
    
    time_since_last = datetime.now() - last_sms_sent[alert_type]
    return time_since_last > timedelta(minutes=SMS_COOLDOWN_MINUTES)


def send_sms_alert(alert_title, alert_message, severity="high"):
    """
    Send SMS alert via Twilio for critical system issues
    
    Args:
        alert_title: Title of the alert
        alert_message: Detailed message
        severity: Alert severity level (high, medium, low)
    
    Returns:
        bool: True if SMS sent successfully, False otherwise
    """
    
    
    if severity != "high":
        return False
    
    
    if not should_send_sms(alert_title):
        print(f"SMS cooldown active for '{alert_title}'. Skipping.")
        return False
    
    try:
        
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        
        
        message_body = f"""
🚨 SOLAR PANEL ALERT 🚨

{alert_title}

{alert_message}

Time: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

Please check your dashboard immediately.
        """.strip()
        
        
        message = client.messages.create(
            body=message_body,
            from_=TWILIO_PHONE_NUMBER,
            to=RECIPIENT_PHONE_NUMBER
        )
        
        
        last_sms_sent[alert_title] = datetime.now()
        
        print(f"✅ SMS Alert sent successfully! SID: {message.sid}")
        return True
        
    except Exception as e:
        print(f"❌ Failed to send SMS: {str(e)}")
        return False


def send_critical_alerts(ai_insights):
    """
    Send SMS for all critical (high severity) alerts from AI insights
    
    Args:
        ai_insights: Dict containing alerts from generate_ai_insights
    """
    
    if not ai_insights or 'alerts' not in ai_insights:
        return
    
    alerts = ai_insights['alerts']
    
    
    critical_alerts = [alert for alert in alerts if alert.get('severity') == 'high']
    
    if not critical_alerts:
        print("No critical alerts to send via SMS")
        return
    
    print(f"Found {len(critical_alerts)} critical alert(s)")
    
    for alert in critical_alerts:
        title = alert.get('title', 'System Alert')
        message = alert.get('message', 'Critical issue detected')
        severity = alert.get('severity', 'high')
        
        send_sms_alert(title, message, severity)


def send_defect_detection_alert(defect_count, defects):
    """
    Send SMS when solar panel defects are detected
    
    Args:
        defect_count: Number of defects detected
        defects: List of defect objects with class and confidence
    """
    
    
    if defect_count == 0:
        return
    
   
    defect_summary = ", ".join([
        f"{d['class']} ({d['confidence']*100:.0f}%)" 
        for d in defects[:3]  
    ])
    
    if defect_count > 3:
        defect_summary += f" and {defect_count - 3} more"
    
    alert_title = f"{defect_count} Defect(s) Detected"
    alert_message = f"Defects found: {defect_summary}. Immediate inspection recommended."
    
    send_sms_alert(alert_title, alert_message, severity="high")
