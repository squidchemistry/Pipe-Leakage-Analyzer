"""
Fiber Optic Pipeline Leak Detection System — Main Application

FastAPI server providing:
  - REST API endpoints for sensor data, pipeline status, alerts, and history
  - WebSocket endpoint for real-time updates
  - Background task running the sensor simulator
  - Leak detection integration
"""

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, WebSocket, WebSocketDisconnect, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import desc, func

from database import get_db, init_db, engine
from models import Sensor, SensorReading, Alert
from leak_detection import detect_leak, ml_detector, generate_training_data
from simulator import pipeline_simulator

# ─── Logging ─────────────────────────────────────────────────────────────────
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("leak-analyzer")

# ─── Pydantic Schemas ────────────────────────────────────────────────────────

class SensorDataIn(BaseModel):
    sensor_id: int
    vibration_value: float = Field(..., alias="vibration")
    light_intensity: float
    temperature: float
    pipeline_km_position: float = Field(..., alias="km_position")
    timestamp: Optional[str] = None

    class Config:
        populate_by_name = True


class SensorDataOut(BaseModel):
    sensor_id: int
    sensor_name: str
    km_position: float
    vibration: float
    light_intensity: float
    temperature: float
    timestamp: str


class AlertOut(BaseModel):
    id: int
    sensor_id: int
    leak_location: float
    severity: str
    message: Optional[str]
    acknowledged: bool
    created_at: str


class PipelineStatusOut(BaseModel):
    total_sensors: int
    active_sensors: int
    warning_sensors: int
    critical_sensors: int
    total_alerts: int
    unacknowledged_alerts: int
    pipeline_length_km: float
    sensors: list[dict]
    active_leak: Optional[dict]


class LeakDetectionResult(BaseModel):
    leak_detected: bool
    location_km: float
    severity: Optional[str]
    sensor_id: int
    timestamp: str
    details: dict


# ─── WebSocket Manager ───────────────────────────────────────────────────────

class ConnectionManager:
    """Manages active WebSocket connections for real-time broadcasting."""

    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket connected. Total: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)
        logger.info(f"WebSocket disconnected. Total: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        """Broadcast JSON message to all connected clients."""
        dead = []
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                dead.append(connection)
        for conn in dead:
            self.active_connections.remove(conn)


ws_manager = ConnectionManager()

# ─── Background Simulator Task ───────────────────────────────────────────────

simulator_running = False


async def run_simulator():
    """Background task that generates simulated sensor data every 3 seconds."""
    global simulator_running
    simulator_running = True
    logger.info("🚀 Sensor simulator started")

    while simulator_running:
        try:
            readings = pipeline_simulator.generate_readings()

            from database import SessionLocal
            db = SessionLocal()
            try:
                all_reading_data = []
                all_alerts = []

                for reading_data in readings:
                    # Ensure sensor exists
                    sensor = db.query(Sensor).filter(Sensor.id == reading_data["sensor_id"]).first()
                    if not sensor:
                        sensor = Sensor(
                            id=reading_data["sensor_id"],
                            name=reading_data["sensor_name"],
                            km_position=reading_data["km_position"],
                            status="active",
                        )
                        db.add(sensor)
                        db.flush()

                    # Store reading
                    db_reading = SensorReading(
                        sensor_id=reading_data["sensor_id"],
                        vibration=reading_data["vibration"],
                        light_intensity=reading_data["light_intensity"],
                        temperature=reading_data["temperature"],
                        timestamp=datetime.fromisoformat(reading_data["timestamp"]),
                    )
                    db.add(db_reading)

                    # Run leak detection
                    result = detect_leak(
                        sensor_id=reading_data["sensor_id"],
                        vibration=reading_data["vibration"],
                        light_intensity=reading_data["light_intensity"],
                        temperature=reading_data["temperature"],
                        km_position=reading_data["km_position"],
                        timestamp=reading_data["timestamp"],
                    )

                    # Update sensor status
                    if result["leak_detected"]:
                        severity = result["severity"]
                        if severity in ("critical", "high"):
                            sensor.status = "critical"
                        elif severity == "medium":
                            sensor.status = "warning"
                        else:
                            sensor.status = "active"

                        # Create alert
                        alert = Alert(
                            sensor_id=reading_data["sensor_id"],
                            leak_location=reading_data["km_position"],
                            severity=severity,
                            message=f"Leak detected near {reading_data['km_position']} km — "
                                    f"Vibration: {reading_data['vibration']:.1f}, "
                                    f"Light: {reading_data['light_intensity']:.1f}",
                        )
                        db.add(alert)
                        all_alerts.append({
                            "sensor_id": reading_data["sensor_id"],
                            "leak_location": reading_data["km_position"],
                            "severity": severity,
                            "message": alert.message,
                            "created_at": datetime.now(timezone.utc).isoformat(),
                        })
                    else:
                        sensor.status = "active"

                    all_reading_data.append(reading_data)

                db.commit()

                # Broadcast to WebSocket clients
                await ws_manager.broadcast({
                    "type": "sensor_update",
                    "data": all_reading_data,
                    "alerts": all_alerts,
                    "active_leak": pipeline_simulator.get_active_leak(),
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                })

            finally:
                db.close()

        except Exception as e:
            logger.error(f"Simulator error: {e}")

        await asyncio.sleep(3)


# ─── Application Lifecycle ───────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize database and start background simulator on startup."""
    logger.info("🔧 Initializing database...")
    init_db()

    # Seed sensors if table is empty
    from database import SessionLocal
    db = SessionLocal()
    try:
        if db.query(Sensor).count() == 0:
            logger.info("📡 Seeding sensor nodes...")
            for s in pipeline_simulator.get_sensor_list():
                sensor = Sensor(
                    id=s["sensor_id"],
                    name=s["name"],
                    km_position=s["km_position"],
                    status="active",
                )
                db.add(sensor)
            db.commit()
    finally:
        db.close()

    # Train ML model
    logger.info("🧠 Training ML anomaly detector...")
    training_data = generate_training_data(2000)
    ml_detector.train(training_data)
    logger.info(f"✅ ML model trained on {ml_detector.training_samples} samples")

    # Start simulator
    simulator_task = asyncio.create_task(run_simulator())

    yield

    # Shutdown
    global simulator_running
    simulator_running = False
    simulator_task.cancel()
    logger.info("🛑 Shutdown complete")


# ─── FastAPI App ─────────────────────────────────────────────────────────────

app = FastAPI(
    title="Fiber Optic Pipeline Leak Detection System",
    description="Real-time monitoring and leak detection for 80 km ash slurry pipeline",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ─── REST Endpoints ─────────────────────────────────────────────────────────

@app.post("/sensor-data", response_model=LeakDetectionResult)
async def receive_sensor_data(data: SensorDataIn, db: Session = Depends(get_db)):
    """Receive sensor data from an external source and run leak detection."""
    sensor = db.query(Sensor).filter(Sensor.id == data.sensor_id).first()
    if not sensor:
        raise HTTPException(status_code=404, detail=f"Sensor {data.sensor_id} not found")

    # Store reading
    reading = SensorReading(
        sensor_id=data.sensor_id,
        vibration=data.vibration_value,
        light_intensity=data.light_intensity,
        temperature=data.temperature,
        timestamp=datetime.fromisoformat(data.timestamp) if data.timestamp else datetime.now(timezone.utc),
    )
    db.add(reading)

    # Detect leak
    result = detect_leak(
        sensor_id=data.sensor_id,
        vibration=data.vibration_value,
        light_intensity=data.light_intensity,
        temperature=data.temperature,
        km_position=data.pipeline_km_position,
        timestamp=data.timestamp,
    )

    if result["leak_detected"]:
        alert = Alert(
            sensor_id=data.sensor_id,
            leak_location=data.pipeline_km_position,
            severity=result["severity"],
            message=f"Leak detected near {data.pipeline_km_position} km",
        )
        db.add(alert)

        if result["severity"] in ("critical", "high"):
            sensor.status = "critical"
        elif result["severity"] == "medium":
            sensor.status = "warning"

        # Broadcast alert
        await ws_manager.broadcast({
            "type": "alert",
            "data": {
                "sensor_id": data.sensor_id,
                "leak_location": data.pipeline_km_position,
                "severity": result["severity"],
                "message": alert.message,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
        })

    db.commit()
    return result


@app.get("/pipeline-status", response_model=PipelineStatusOut)
async def get_pipeline_status(db: Session = Depends(get_db)):
    """Get overall pipeline status with all sensor states."""
    sensors = db.query(Sensor).order_by(Sensor.km_position).all()
    total_alerts = db.query(Alert).count()
    unack = db.query(Alert).filter(Alert.acknowledged == False).count()

    sensor_list = []
    active = warning = critical = 0
    for s in sensors:
        latest_reading = (
            db.query(SensorReading)
            .filter(SensorReading.sensor_id == s.id)
            .order_by(desc(SensorReading.timestamp))
            .first()
        )
        sensor_data = {
            "id": s.id,
            "name": s.name,
            "km_position": s.km_position,
            "status": s.status,
            "latest_reading": None,
        }
        if latest_reading:
            sensor_data["latest_reading"] = {
                "vibration": latest_reading.vibration,
                "light_intensity": latest_reading.light_intensity,
                "temperature": latest_reading.temperature,
                "timestamp": latest_reading.timestamp.isoformat(),
            }
        sensor_list.append(sensor_data)

        if s.status == "active":
            active += 1
        elif s.status == "warning":
            warning += 1
        elif s.status in ("critical",):
            critical += 1

    return PipelineStatusOut(
        total_sensors=len(sensors),
        active_sensors=active,
        warning_sensors=warning,
        critical_sensors=critical,
        total_alerts=total_alerts,
        unacknowledged_alerts=unack,
        pipeline_length_km=80.0,
        sensors=sensor_list,
        active_leak=pipeline_simulator.get_active_leak(),
    )


@app.get("/alerts")
async def get_alerts(
    limit: int = Query(50, ge=1, le=500),
    unacknowledged_only: bool = Query(False),
    db: Session = Depends(get_db),
):
    """Get recent leak alerts."""
    query = db.query(Alert).order_by(desc(Alert.created_at))
    if unacknowledged_only:
        query = query.filter(Alert.acknowledged == False)
    alerts = query.limit(limit).all()

    return [
        {
            "id": a.id,
            "sensor_id": a.sensor_id,
            "leak_location": a.leak_location,
            "severity": a.severity,
            "message": a.message,
            "acknowledged": a.acknowledged,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in alerts
    ]


@app.put("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)):
    """Mark an alert as acknowledged."""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.acknowledged = True
    db.commit()
    return {"status": "acknowledged", "alert_id": alert_id}


@app.get("/sensor-history")
async def get_sensor_history(
    sensor_id: Optional[int] = Query(None),
    hours: int = Query(1, ge=1, le=168),
    limit: int = Query(200, ge=1, le=5000),
    db: Session = Depends(get_db),
):
    """Get historical sensor readings."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    query = (
        db.query(SensorReading)
        .filter(SensorReading.timestamp >= cutoff)
        .order_by(desc(SensorReading.timestamp))
    )
    if sensor_id:
        query = query.filter(SensorReading.sensor_id == sensor_id)
    readings = query.limit(limit).all()

    return [
        {
            "id": r.id,
            "sensor_id": r.sensor_id,
            "vibration": r.vibration,
            "light_intensity": r.light_intensity,
            "temperature": r.temperature,
            "timestamp": r.timestamp.isoformat() if r.timestamp else None,
        }
        for r in readings
    ]


@app.get("/sensors")
async def get_sensors(db: Session = Depends(get_db)):
    """Get all sensor nodes."""
    sensors = db.query(Sensor).order_by(Sensor.km_position).all()
    return [
        {
            "id": s.id,
            "name": s.name,
            "km_position": s.km_position,
            "status": s.status,
        }
        for s in sensors
    ]


@app.post("/simulator/inject-leak")
async def inject_leak(km_position: Optional[float] = Query(None)):
    """Manually inject a leak event into the simulator."""
    pipeline_simulator.inject_leak(km_position=km_position)
    return {
        "status": "leak_injected",
        "leak": pipeline_simulator.get_active_leak(),
    }


@app.get("/ml-predict")
async def ml_predict(
    vibration: float = Query(...),
    light_intensity: float = Query(...),
    temperature: float = Query(...),
):
    """Run ML anomaly prediction on given sensor values."""
    result = ml_detector.predict(vibration, light_intensity, temperature)
    return result


# ─── WebSocket Endpoint ─────────────────────────────────────────────────────

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """Real-time WebSocket for streaming sensor data and alerts to the frontend."""
    await ws_manager.connect(websocket)
    try:
        while True:
            # Keep connection alive, accept any incoming messages
            data = await websocket.receive_text()
            # Clients can send commands like {"action": "inject_leak", "km": 42}
            try:
                msg = json.loads(data)
                if msg.get("action") == "inject_leak":
                    km = msg.get("km")
                    pipeline_simulator.inject_leak(km_position=km)
                    await websocket.send_json({
                        "type": "leak_injected",
                        "data": pipeline_simulator.get_active_leak(),
                    })
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


# ─── Health Check ────────────────────────────────────────────────────────────

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "simulator_running": simulator_running,
        "ml_model_trained": ml_detector.is_trained,
        "websocket_connections": len(ws_manager.active_connections),
    }
