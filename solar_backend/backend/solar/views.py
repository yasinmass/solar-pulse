from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User
from rest_framework_simplejwt.tokens import RefreshToken
import joblib, os, datetime
import pandas as pd
import requests
from .sms_alerts import send_critical_alerts
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# model_defect = joblib.load(os.path.join(BASE_DIR, "solar/solar_defect_model.pkl"))
# defect_encoder = joblib.load(os.path.join(BASE_DIR, "solar/defect_encoder.pkl"))
# time_encoder = joblib.load(os.path.join(BASE_DIR, "solar/time_encoder.pkl"))


OPENWEATHER_API_KEY = os.environ.get('OPENWEATHER_API_KEY', '')

LAT = float(os.environ.get('LAT', '13.0827'))
LON = float(os.environ.get('LON', '80.2707'))

BAD_WEATHER = ["RAIN", "DRIZZLE", "THUNDERSTORM", "CLOUDS"]


def get_weather_data():
    try:
        url = (
            f"https://api.openweathermap.org/data/2.5/weather"
            f"?lat={LAT}&lon={LON}&appid={OPENWEATHER_API_KEY}&units=metric"
        )

        res = requests.get(url, timeout=5)
        data = res.json()

        return {
            "temperature": data["main"]["temp"],
            "humidity": data["main"]["humidity"],
            "clouds": data["clouds"]["all"],
            "weather_main": data["weather"][0]["main"]
        }

    except Exception as e:
        print("Weather error:", e)
        return None



def calculate_expected_efficiency(weather):
    base = 100

    cloud_loss = weather["clouds"] * 0.3
    temp_loss = max(0, (weather["temperature"] - 25) * 0.4)
    humidity_loss = weather["humidity"] * 0.05

    expected = base - cloud_loss - temp_loss - humidity_loss
    return max(round(expected, 2), 10)



def suggest_action(defect, eff_drop):
    if defect == "CLEAN":
        return "No action needed"
    if defect == "DUST":
        return "Panel cleaning required" if eff_drop > 20 else "Monitor dust buildup"
    if defect == "ELECTRICAL":
        return "Inspect inverter, wiring, and connectors"
    if defect == "PHYSICAL":
        return "Check panel surface for cracks or shading"
    return "Manual inspection required"



def generate_ai_insights(sensor_data, weather, efficiency_drop, dust_index):
    """
    Generate AI-powered insights based on sensor data, weather, and system performance
    Returns actionable recommendations and alerts
    """
    
    insights = []
    alerts = []
    recommendations = []
    
   
    efficiency = sensor_data.get('efficiency', 0)
    temperature = sensor_data.get('temperature', 0)
    lux = sensor_data.get('lux', 0)
    actual_power = sensor_data.get('actual_power', 0)
    voltage = sensor_data.get('voltage', 0)
    current = sensor_data.get('current', 0)
    
   
    if efficiency >= 90:
        insights.append({
            "type": "success",
            "title": "Excellent Performance",
            "message": f"System operating at {efficiency:.1f}% efficiency - above optimal threshold",
            "icon": "check-circle"
        })
    elif efficiency >= 75:
        insights.append({
            "type": "info",
            "title": "Good Performance",
            "message": f"System efficiency at {efficiency:.1f}% - within normal range",
            "icon": "info"
        })
    else:
        alerts.append({
            "type": "warning",
            "title": "Low Efficiency Detected",
            "message": f"System efficiency at {efficiency:.1f}% - below optimal threshold",
            "severity": "medium",
            "icon": "alert-triangle"
        })
        recommendations.append("Investigate causes of efficiency drop - check for dust, shading, or equipment issues")
    
    # === Dust Analysis ===
    if dust_index > 50:
        alerts.append({
            "type": "critical",
            "title": "Critical Dust Accumulation",
            "message": f"Dust index at {dust_index:.1f}% - immediate cleaning required",
            "severity": "high",
            "icon": "alert-circle"
        })
        recommendations.append("Schedule immediate panel cleaning to restore efficiency")
        estimated_loss = dust_index * 0.35
        insights.append({
            "type": "warning",
            "title": "Dust Impact",
            "message": f"Estimated power loss: {estimated_loss:.1f}W due to dust accumulation",
            "icon": "droplet"
        })
    elif dust_index > 30:
        alerts.append({
            "type": "warning",
            "title": "Moderate Dust Buildup",
            "message": f"Dust index at {dust_index:.1f}% - cleaning recommended soon",
            "severity": "medium",
            "icon": "alert-triangle"
        })
        recommendations.append("Plan panel cleaning within the next few days")
    elif dust_index > 15:
        insights.append({
            "type": "info",
            "title": "Minor Dust Detected",
            "message": f"Dust index at {dust_index:.1f}% - monitor levels",
            "icon": "eye"
        })
    
    
    if temperature > 35:
        alerts.append({
            "type": "warning",
            "title": "High Panel Temperature",
            "message": f"Panel temperature at {temperature:.1f}°C - may reduce efficiency",
            "severity": "medium",
            "icon": "thermometer"
        })
        recommendations.append("Ensure adequate ventilation; high temperatures reduce panel efficiency by ~0.4% per °C above 25°C")
    elif temperature < 10:
        insights.append({
            "type": "info",
            "title": "Low Temperature",
            "message": f"Panel temperature at {temperature:.1f}°C - slight efficiency boost expected",
            "icon": "snowflake"
        })
    
    
    if lux < 20000:
        insights.append({
            "type": "info",
            "title": "Low Light Conditions",
            "message": f"Light intensity at {lux:.0f} lux - reduced power output expected",
            "icon": "cloud"
        })
    elif lux > 80000:
        insights.append({
            "type": "success",
            "title": "Optimal Sunlight",
            "message": f"Excellent light conditions at {lux:.0f} lux",
            "icon": "sun"
        })
    
    
    if weather:
        condition = weather.get('weather_main', '').upper()
        clouds = weather.get('clouds', 0)
        humidity = weather.get('humidity', 0)
        
        if condition in BAD_WEATHER:
            insights.append({
                "type": "warning",
                "title": "Weather Impact",
                "message": f"{condition.title()} conditions affecting performance",
                "icon": "cloud-rain"
            })
        
        if clouds > 70:
            insights.append({
                "type": "info",
                "title": "High Cloud Cover",
                "message": f"{clouds}% cloud cover - expect reduced output",
                "icon": "cloud"
            })
        elif clouds < 20:
            insights.append({
                "type": "success",
                "title": "Clear Skies",
                "message": f"Only {clouds}% cloud cover - optimal for generation",
                "icon": "sun"
            })
        
        if humidity > 80:
            insights.append({
                "type": "info",
                "title": "High Humidity",
                "message": f"Humidity at {humidity}% - may slightly reduce efficiency",
                "icon": "droplet"
            })
    
    
    if efficiency_drop > 25:
        alerts.append({
            "type": "critical",
            "title": "Severe Efficiency Drop",
            "message": f"{efficiency_drop:.1f}% below expected - immediate action required",
            "severity": "high",
            "icon": "alert-octagon"
        })
        recommendations.append("Perform comprehensive system check: panels, inverter, wiring, and connections")
    elif efficiency_drop > 15:
        alerts.append({
            "type": "warning",
            "title": "Moderate Efficiency Drop",
            "message": f"{efficiency_drop:.1f}% below expected performance",
            "severity": "medium",
            "icon": "trending-down"
        })
        recommendations.append("Investigate potential causes and schedule maintenance")
    
   
    if actual_power > 0:
        expected_power = 5000  
        power_percentage = (actual_power / expected_power) * 100
        
        if power_percentage < 50 and lux > 40000:  
            alerts.append({
                "type": "warning",
                "title": "Low Power Output",
                "message": f"Generating only {actual_power:.0f}W ({power_percentage:.0f}% of capacity) despite good conditions",
                "severity": "medium",
                "icon": "zap-off"
            })
            recommendations.append("Check inverter status and electrical connections")
    
    
    if voltage > 0 and current > 0:
        calculated_power = voltage * current
        power_diff = abs(calculated_power - actual_power)
        
        if power_diff > actual_power * 0.1:  
            insights.append({
                "type": "warning",
                "title": "Power Measurement Discrepancy",
                "message": f"Calculated power ({calculated_power:.0f}W) differs from measured ({actual_power:.0f}W)",
                "icon": "alert-triangle"
            })
    
   
    if not recommendations:  
        recommendations.append("System performing optimally - maintain regular cleaning schedule")
        recommendations.append("Monitor daily performance trends for early issue detection")
    
    
    if dust_index < 15 and efficiency > 85:
        recommendations.append("Excellent system health - continue current maintenance practices")
    
    return {
        "insights": insights,
        "alerts": alerts,
        "recommendations": recommendations,
        "summary": {
            "totalInsights": len(insights),
            "totalAlerts": len(alerts),
            "overallHealth": "excellent" if efficiency > 90 else "good" if efficiency > 75 else "needs_attention",
            "priorityActions": len([a for a in alerts if a.get("severity") == "high"])
        }
    }



latest = {}



@api_view(["POST"])
def signup(request):
    username = request.data.get("username")
    email = request.data.get("email")
    password = request.data.get("password")

    errors = {}

    if not username:
        errors["username"] = "Username is required"
    if not password or len(password) < 8:
        errors["password"] = "Password must be at least 8 characters"
    if User.objects.filter(username=username).exists():
        errors["username"] = "Username already exists"
    if email and User.objects.filter(email=email).exists():
        errors["email"] = "Email already exists"

    if errors:
        return Response(errors, status=400)

    
    user = User.objects.create_user(username=username, email=email, password=password)
    
    
    refresh = RefreshToken.for_user(user)
    
    return Response({
        "message": "User created successfully",
        "access": str(refresh.access_token),
        "refresh": str(refresh),
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email
        }
    })



@api_view(["POST"])
def receive_data(request):
    global latest
    latest = request.data
    latest["timestamp"] = str(datetime.datetime.now())
    return Response({"message": "Data received successfully"})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def dashboard_api(request):

    if not latest:
        return Response({"error": "No sensor data yet"}, status=400)

   
    lux = float(latest.get("lux", 0))
    dust_index = float(latest.get("dust_index", 0))
    voltage = float(latest.get("voltage", 0))
    current = float(latest.get("current", 0))
    actual_power = float(latest.get("actual_power", 0))
    efficiency = float(latest.get("efficiency", 0))
    temperature = float(latest.get("temperature", 0))
    time_of_day = latest.get("time_of_day", "AFTERNOON").upper()

    
    try:
        time_encoded = int(time_encoder.transform([time_of_day])[0])
    except:
        time_encoded = 0

   
    weather = get_weather_data()

    if not weather:
        return Response({"error": "Weather service unavailable"}, status=500)

    condition = weather["weather_main"].upper()
    expected_eff = calculate_expected_efficiency(weather)

    
    efficiency_drop = round(max(0, expected_eff - efficiency), 2)

 
    if condition in BAD_WEATHER:
        weekly_trend = [
            {"day": "Mon", "efficiency": 96.8, "power": 4500},
            {"day": "Tue", "efficiency": 95.2, "power": 4400},
            {"day": "Wed", "efficiency": 93.1, "power": 4200},
            {"day": "Thu", "efficiency": 91.5, "power": 4000},
            {"day": "Fri", "efficiency": 87.3, "power": 3800},
            {"day": "Sat", "efficiency": 84.2, "power": 3600},
            {"day": "Sun", "efficiency": efficiency, "power": actual_power},
        ]
        
        power_loss = [
            {"day": "Mon", "loss": 2.1},
            {"day": "Tue", "loss": 2.8},
            {"day": "Wed", "loss": 4.2},
            {"day": "Thu", "loss": 5.5},
            {"day": "Fri", "loss": 8.3},
            {"day": "Sat", "loss": 10.2},
            {"day": "Sun", "loss": dust_index * 0.35},
        ]
        
        return Response({
            "actualPower": round(actual_power, 2),
            "voltage": round(voltage, 2),
            "current": round(current, 2),
            "efficiency": round(efficiency, 2),
            "dustIndex": round(dust_index, 2),
            "servoAngle": latest.get("servo_angle", 0),
            "temperature": round(temperature, 2),
            "lux": round(lux, 2),
            "timeOfDay": time_of_day,

            "weather": weather,
            "expectedEfficiency": expected_eff,
            "efficiencyDrop": efficiency_drop,

            "status": "weather_alert",
            "mlPredictionUsed": False,
            
            "weeklyTrend": weekly_trend,
            "powerLoss": power_loss,
            
            # AI Insights
            "aiInsights": generate_ai_insights(
                sensor_data={'efficiency': efficiency, 'temperature': temperature, 'lux': lux, 'actual_power': actual_power, 'voltage': voltage, 'current': current},
                weather=weather,
                efficiency_drop=efficiency_drop,
                dust_index=dust_index
            ),
            
            "timestamp": latest.get("timestamp", str(datetime.datetime.now()))
        })


    status = "optimal" if efficiency_drop < 15 else "action_required"

    weekly_trend = [
        {"day": "Mon", "efficiency": 96.8, "power": 4500},
        {"day": "Tue", "efficiency": 95.2, "power": 4400},
        {"day": "Wed", "efficiency": 93.1, "power": 4200},
        {"day": "Thu", "efficiency": 91.5, "power": 4000},
        {"day": "Fri", "efficiency": 87.3, "power": 3800},
        {"day": "Sat", "efficiency": 84.2, "power": 3600},
        {"day": "Sun", "efficiency": efficiency, "power": actual_power},
    ]
    
    power_loss = [
        {"day": "Mon", "loss": 2.1},
        {"day": "Tue", "loss": 2.8},
        {"day": "Wed", "loss": 4.2},
        {"day": "Thu", "loss": 5.5},
        {"day": "Fri", "loss": 8.3},
        {"day": "Sat", "loss": 10.2},
        {"day": "Sun", "loss": dust_index * 0.35},  
    ]
    

    ai_insights = generate_ai_insights(
        sensor_data={'efficiency': efficiency, 'temperature': temperature, 'lux': lux, 'actual_power': actual_power, 'voltage': voltage, 'current': current},
        weather=weather,
        efficiency_drop=efficiency_drop,
        dust_index=dust_index
    )
    

    send_critical_alerts(ai_insights)

    return Response({

        "actualPower": round(actual_power, 2),
        "voltage": round(voltage, 2),
        "current": round(current, 2),
        "efficiency": round(efficiency, 2),
        "dustIndex": round(dust_index, 2),
        "servoAngle": latest.get("servo_angle", 0),
        "temperature": round(temperature, 2),
        "lux": round(lux, 2),
        "timeOfDay": time_of_day,
  
        "weather": weather,
        "expectedEfficiency": expected_eff,
        "efficiencyDrop": efficiency_drop,

        "status": status,
        "mlPredictionUsed": False,
        
      
        "weeklyTrend": weekly_trend,
        "powerLoss": power_loss,
        
       
        "aiInsights": ai_insights,
        

        "timestamp": latest.get("timestamp", str(datetime.datetime.now()))
    })
