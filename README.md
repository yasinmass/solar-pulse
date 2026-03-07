# ☀️ SolarPulse — Smart Solar Panel Monitoring System

SolarPulse is a full-stack IoT solar panel monitoring system that tracks **real-time energy production**, detects **efficiency drops**, and identifies **surface defects** such as dust, dirt, bird droppings, and shading. It provides performance analytics, AI-powered insights, smart SMS alerts, and maintenance recommendations to maximize solar output and system lifespan.

---

## 🏗️ Architecture

```
☀️ ESP32 + Sensors  ──POST──►  🔧 Django REST API  ◄──►  🎨 React Dashboard
  (Wokwi Simulation)              (Python Backend)           (Vite + TailwindCSS)
        │                               │
        │                         🤖 ML Models
        │                         (YOLOv8 + sklearn)
        │                               │
        └──────── SMS Alerts via Twilio ┘
```

---

## 📁 Project Structure

```
solar-pulse/
├── solar_backend/        # Django REST API
│   └── backend/
│       ├── backend/      # Django project config
│       ├── solar/        # Main app (views, ML, SMS alerts)
│       ├── .env          # ← Your secrets go here (never commit!)
│       └── manage.py
│
├── solar_frontend/       # React + Vite + TypeScript UI
│   └── frontend/
│       ├── src/
│       │   ├── pages/    # Dashboard, Defects, Analytics, etc.
│       │   ├── components/
│       │   ├── services/ # API client
│       │   └── contexts/ # Auth, Language
│       └── public/       # Static assets
│
└── solar_simulation/     # ESP32 firmware (PlatformIO + Wokwi)
    ├── src/main.cpp
    ├── diagram.json      # Virtual circuit
    └── platformio.ini
```

---

## ⚙️ Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.10+ | Backend |
| Node.js | 18+ | Frontend |
| npm | 9+ | Frontend package manager |
| PlatformIO | Latest | Firmware (optional) |
| Wokwi VS Code Extension | Latest | Hardware simulation (optional) |

---

## 🚀 Getting Started

### 1. Clone the Repository

```bash
git clone https://github.com/Keerthivarman07/solar-pulse.git
cd solar-pulse
```

---

### 2. 🔧 Backend Setup (Django)

#### 2a. Create a virtual environment

```bash
cd solar_backend/backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

#### 2b. Install dependencies

```bash
pip install django djangorestframework djangorestframework-simplejwt django-cors-headers twilio requests pandas joblib scikit-learn python-dotenv
```

#### 2c. Set up environment variables

Create the file `solar_backend/backend/.env` with your credentials:

```env
# Django
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=*

# CORS
CSRF_TRUSTED_ORIGINS=http://localhost:5173

# OpenWeatherMap API (https://openweathermap.org/api)
OPENWEATHER_API_KEY=your_openweather_api_key

# Optional: Your solar panel GPS coordinates (defaults to Chennai, India)
LAT=13.0827
LON=80.2707

# Twilio SMS Alerts (https://www.twilio.com/console)
TWILIO_ACCOUNT_SID=your_twilio_account_sid
TWILIO_AUTH_TOKEN=your_twilio_auth_token
TWILIO_PHONE_NUMBER=+1xxxxxxxxxx
RECIPIENT_PHONE_NUMBER=+91xxxxxxxxxx

# Roboflow YOLO Defect Detection API (https://roboflow.com)
YOLO_API_KEY=your_roboflow_api_key
YOLO_API_URL=https://detect.roboflow.com/your-project/version
```

> **Note:** The `.env` file is already in `.gitignore` and will never be committed.

#### 2d. Run database migrations

```bash
python manage.py migrate
```

#### 2e. Start the Django server

```bash
python manage.py runserver 0.0.0.0:8000
```

The backend will be available at: **http://localhost:8000**

---

### 3. 🎨 Frontend Setup (React + Vite)

#### 3a. Install dependencies

```bash
cd solar_frontend/frontend
npm install
```

#### 3b. Start the development server

```bash
npm run dev
```

The frontend will be available at: **http://localhost:5173**

---

### 4. 🔌 IoT Simulation Setup (ESP32 + Wokwi) — *Optional*

The firmware simulates an ESP32 with the following sensors:
- **LDR** (photoresistor) → Light intensity (Lux)
- **DHT22** → Temperature & humidity
- **Potentiometers** → Simulated dust index, voltage, and current sensors

#### 4a. Install PlatformIO

Install the [PlatformIO IDE extension](https://platformio.org/install/ide?install=vscode) for VS Code.

#### 4b. Install the Wokwi Simulator extension

Install the [Wokwi for VS Code](https://marketplace.visualstudio.com/items?itemName=Wokwi.wokwi-vscode) extension.

#### 4c. Configure the backend URL in firmware

Open `solar_simulation/src/main.cpp` and update the server URL to point to your machine's IP:

```cpp
// Line 23 — replace with your actual local IP
const char* serverURL = "http://YOUR_LOCAL_IP:8000/api/data/";
```

> **Tip:** Find your local IP with `ipconfig` (Windows) or `ip addr` (Linux/macOS).

#### 4d. Build and simulate

1. Open the `solar_simulation/` folder in VS Code
2. Run **PlatformIO: Build** to compile the firmware
3. Press **F1** → `Wokwi: Start Simulator` to run the virtual circuit
4. The ESP32 will start sending sensor data to your Django backend every 2 seconds

---

## 🌐 API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| `POST` | `/api/signup/` | ❌ | Register a new user |
| `POST` | `/api/login/` | ❌ | Login (returns JWT tokens) |
| `POST` | `/api/token/refresh/` | ❌ | Refresh JWT access token |
| `POST` | `/api/data/` | ❌ | Receive sensor data from ESP32 |
| `GET`  | `/api/dashboard/` | ✅ JWT | Get dashboard data + AI insights |
| `POST` | `/api/detect-defects/` | ✅ JWT | Upload image for defect detection |
| `GET`  | `/api/detection-history/` | ✅ JWT | Get defect detection history |

---

## 🖥️ Running Both Servers Together

Open **two terminals** and run:

**Terminal 1 — Backend:**
```bash
cd solar_backend/backend
venv\Scripts\activate     # Windows
python manage.py runserver 0.0.0.0:8000
```

**Terminal 2 — Frontend:**
```bash
cd solar_frontend/frontend
npm run dev
```

Then open your browser at **http://localhost:5173**

---

## 🔑 First-Time Login

1. Go to **http://localhost:5173**
2. Click **Get Started** → **Sign Up**
3. Create an account
4. Log in and access the dashboard

---

## 📱 Features

| Feature | Description |
|---------|-------------|
| **Real-time Dashboard** | Live energy, voltage, current, efficiency, dust index |
| **AI Insights** | Smart recommendations based on sensor data + weather |
| **Defect Detection** | Upload panel images → YOLOv8 detects cracks, soiling, hotspots |
| **Weather Integration** | OpenWeatherMap-powered expected efficiency calculations |
| **SMS Alerts** | Twilio SMS sent for critical alerts (high severity only) |
| **Analytics** | Weekly trends, power loss charts |
| **Multi-language** | i18n support via Language Context |
| **JWT Auth** | Secure token-based authentication |

---

## 🛠️ Tech Stack

### Backend
- **Django 5.x** + Django REST Framework
- **SimpleJWT** for authentication
- **scikit-learn** for ML defect model
- **YOLOv8 / Roboflow API** for image-based defect detection
- **Twilio** for SMS alerts
- **OpenWeatherMap API** for weather data

### Frontend
- **React 18** + **TypeScript**
- **Vite** (build tool)
- **TailwindCSS** + **shadcn/ui**
- **Recharts** for data visualization
- **Framer Motion** for animations
- **Tanstack Query** for data fetching

### IoT Firmware
- **ESP32 DevKit v4**
- **DHT22** temperature & humidity sensor
- **LDR** (photoresistor) for light intensity
- **Arduino framework** via PlatformIO
- **Wokwi** for browser-based simulation

---

## 🔧 Environment Variables Reference

| Variable | Required | Description |
|----------|----------|-------------|
| `SECRET_KEY` | ✅ | Django secret key |
| `DEBUG` | ✅ | `True` for dev, `False` for production |
| `ALLOWED_HOSTS` | ✅ | Comma-separated allowed hosts |
| `CSRF_TRUSTED_ORIGINS` | ✅ | Comma-separated trusted origins |
| `OPENWEATHER_API_KEY` | ✅ | OpenWeatherMap API key |
| `LAT` | ❌ | Latitude of solar panel location (default: 13.0827) |
| `LON` | ❌ | Longitude of solar panel location (default: 80.2707) |
| `TWILIO_ACCOUNT_SID` | ❌ | Twilio account SID (for SMS alerts) |
| `TWILIO_AUTH_TOKEN` | ❌ | Twilio auth token |
| `TWILIO_PHONE_NUMBER` | ❌ | Your Twilio phone number |
| `RECIPIENT_PHONE_NUMBER` | ❌ | Phone number to receive alerts |
| `YOLO_API_KEY` | ❌ | Roboflow API key (for defect detection) |
| `YOLO_API_URL` | ❌ | Roboflow project endpoint URL |

---

## 🐛 Troubleshooting

### Frontend can't reach backend
- Make sure Django is running on `0.0.0.0:8000` (not just `localhost`)
- Check `CORS_ALLOW_ALL_ORIGINS = True` is set in `settings.py`
- Ensure `CSRF_TRUSTED_ORIGINS` includes `http://localhost:5173`

### Wokwi can't reach Django
- The Wokwi simulator uses your **host machine's IP**, not `localhost`
- Find your IP: `ipconfig` → IPv4 Address under your active adapter
- Update `serverURL` in `main.cpp` with that IP

### SMS alerts not sending
- Verify your Twilio credentials in `.env`
- Check that `RECIPIENT_PHONE_NUMBER` is in E.164 format: `+91XXXXXXXXXX`
- SMS are only sent for `severity: "high"` alerts with a 30-minute cooldown

### Defect detection returns error
- Ensure `YOLO_API_KEY` and `YOLO_API_URL` are set in `.env`
- To use the local model instead, set `USE_LOCAL_MODEL = True` in `defect_detection.py` and ensure `ultralytics` is installed: `pip install ultralytics`

---

## 📄 License

This project is for educational and demonstration purposes.
