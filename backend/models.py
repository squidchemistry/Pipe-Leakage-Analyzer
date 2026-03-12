"""
SQLAlchemy ORM models for the Fiber Optic Pipeline Leak Detection System.

Tables:
  - sensors: Physical sensor nodes placed along the 80 km pipeline
  - sensor_readings: Time-series data from each sensor
  - alerts: Leak detection alerts
"""

from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, Float, String, DateTime, Boolean, ForeignKey, Text
)
from sqlalchemy.orm import relationship
from database import Base


class Sensor(Base):
    __tablename__ = "sensors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    km_position = Column(Float, nullable=False, index=True)
    status = Column(String(20), default="active")  # active, warning, critical, offline
    installed_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    readings = relationship("SensorReading", back_populates="sensor", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="sensor", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Sensor(id={self.id}, km={self.km_position}, status={self.status})>"


class SensorReading(Base):
    __tablename__ = "sensor_readings"

    id = Column(Integer, primary_key=True, index=True)
    sensor_id = Column(Integer, ForeignKey("sensors.id"), nullable=False, index=True)
    vibration = Column(Float, nullable=False)
    light_intensity = Column(Float, nullable=False)
    temperature = Column(Float, nullable=False)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    sensor = relationship("Sensor", back_populates="readings")

    def __repr__(self):
        return f"<SensorReading(sensor={self.sensor_id}, vib={self.vibration}, ts={self.timestamp})>"


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    sensor_id = Column(Integer, ForeignKey("sensors.id"), nullable=False, index=True)
    leak_location = Column(Float, nullable=False)   # km position
    severity = Column(String(20), nullable=False)    # low, medium, high, critical
    message = Column(Text, nullable=True)
    acknowledged = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), index=True)

    sensor = relationship("Sensor", back_populates="alerts")

    def __repr__(self):
        return f"<Alert(id={self.id}, loc={self.leak_location}km, sev={self.severity})>"
