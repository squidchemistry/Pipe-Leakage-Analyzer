# 🔬 Fiber Optic Pipeline Leak Detection System

Real-time monitoring and leak detection system for an **80 km ash slurry pipeline** using simulated fiber optic sensors.

![Dashboard](https://img.shields.io/badge/Dashboard-React%20%2B%20Vite-blue)
![Backend](https://img.shields.io/badge/Backend-FastAPI-green)
![Database](https://img.shields.io/badge/Database-PostgreSQL-blue)
![ML](https://img.shields.io/badge/ML-Isolation%20Forest-purple)

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    React Dashboard (Vite)                    │
│  PipelineMap │ SensorCards │ AlertPanel │ RealTimeGraph      │
│─────────────┤             │            │                     │
│     WebSocket ◄──────────────── REST API ──────────────────► │
└─────────────────────────┬───────────────────────────────────┘
                          │
┌─────────────────────────▼───────────────────────────────────┐
│                  FastAPI Backend (Python)                     │
│  Endpoints │ Leak Detection │ Simulator │ WebSocket Server   │
│─────────────────────────┬───────────────────────────────────┘
│                         │
│  ┌──────────────────────▼─────────────────────────────┐     │
│  │           PostgreSQL Database                       │     │
│  │  sensors │ sensor_readings │ alerts                 │     │
│  └─────────────────────────────────────────────────────┘     │
└──────────────────────────────────────────────────────────────┘
```

---

## 📁 Project Structure

```
Leak Analyzer/
├── backend/
│   ├── main.py              # FastAPI app, endpoints, WebSocket
│   ├── models.py            # SQLAlchemy ORM models
│   ├── database.py          # DB connection & session
│   ├── leak_detection.py    # Anomaly detection + Isolation Forest
│   ├── simulator.py         # 80km pipeline sensor simulator
│   ├── requirements.txt     # Python dependencies
│   └── .env.example         # Environment variable template
│
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   └── client.js    # API + WebSocket client
│   │   ├── components/
│   │   │   ├── PipelineMap.jsx
│   │   │   ├── SensorCard.jsx
│   │   │   ├── AlertPanel.jsx
│   │   │   └── RealTimeGraph.jsx
│   │   ├── App.jsx          # Main dashboard
│   │   ├── App.css
│   │   ├── index.css        # Design system
│   │   └── main.jsx
│   ├── index.html
│   └── package.json
│
└── README.md
```

---

## 🚀 Getting Started

### Prerequisites

- **Python 3.10+**
- **Node.js 18+**
- **PostgreSQL 14+** (running locally)

### 1. Set Up PostgreSQL Database

```bash
# Create the database
psql -U postgres -c "CREATE DATABASE leak_analyzer;"
```

Or use pgAdmin to create a database named `leak_analyzer`.

### 2. Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Mac/Linux)
# source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file (edit if needed)
copy .env.example .env
# (or: cp .env.example .env)

# Run the server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The backend will:
- Create all database tables automatically
- Seed 17 sensor nodes (every 5 km from 0–80 km)
- Train the ML anomaly detection model
- Start the sensor data simulator (generates data every 3 seconds)

### 3. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Start dev server
npm run dev
```

### 4. Open the Dashboard

Navigate to **http://localhost:5173** in your browser.

---

## 🔌 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/sensor-data` | Submit sensor reading & run leak detection |
| `GET`  | `/pipeline-status` | Get overall pipeline & sensor states |
| `GET`  | `/alerts` | List leak alerts (filterable) |
| `PUT`  | `/alerts/{id}/acknowledge` | Acknowledge an alert |
| `GET`  | `/sensor-history` | Historical sensor readings |
| `GET`  | `/sensors` | List all sensor nodes |
| `POST` | `/simulator/inject-leak` | Manually trigger a leak event |
| `GET`  | `/ml-predict` | ML anomaly prediction |
| `GET`  | `/health` | System health check |
| `WS`   | `/ws` | WebSocket for real-time updates |

---

## 🧠 Leak Detection

### Threshold-Based Detection
- **Vibration**: Spike >80% above baseline → Warning; >150% → Critical
- **Light Intensity**: Drop >50% below baseline → Warning; >70% → Critical
- **Temperature**: Rise >40% above baseline → Warning; >80% → Critical

### ML-Based Detection (Isolation Forest)
- Trained on 2000 normal operation samples
- Flags statistical outliers as potential anomalies
- Available via `/ml-predict` endpoint

---

## 🖥️ Dashboard Features

- **Pipeline Map**: Visual 80 km pipeline with 17 color-coded sensor nodes
- **Real-Time Charts**: Vibration, light intensity, and temperature graphs (Recharts)
- **Sensor Cards**: Individual sensor status with live readings
- **Alert Panel**: Severity-coded alerts with acknowledge capability
- **Leak Injection**: "Simulate Leak" button for testing
- **WebSocket**: Real-time updates every 3 seconds
- **Responsive**: Works on desktop and mobile

---

## ⚙️ Configuration

Edit `backend/.env`:

```ini
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/leak_analyzer
```

---

## 📊 Database Schema

### `sensors`
| Column | Type | Description |
|--------|------|-------------|
| id | INT PK | Sensor ID |
| name | VARCHAR(100) | Sensor name (e.g., FOS-001) |
| km_position | FLOAT | Position along pipeline |
| status | VARCHAR(20) | active / warning / critical |
| installed_at | DATETIME | Installation timestamp |

### `sensor_readings`
| Column | Type | Description |
|--------|------|-------------|
| id | INT PK | Reading ID |
| sensor_id | INT FK | Reference to sensor |
| vibration | FLOAT | Vibration level |
| light_intensity | FLOAT | Optical signal strength |
| temperature | FLOAT | Temperature (°C) |
| timestamp | DATETIME | Reading timestamp |

### `alerts`
| Column | Type | Description |
|--------|------|-------------|
| id | INT PK | Alert ID |
| sensor_id | INT FK | Triggering sensor |
| leak_location | FLOAT | Location in km |
| severity | VARCHAR(20) | low / medium / high / critical |
| message | TEXT | Alert description |
| acknowledged | BOOLEAN | Acknowledgement status |
| created_at | DATETIME | Alert timestamp |
