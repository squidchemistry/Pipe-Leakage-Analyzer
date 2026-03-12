"""
Sensor Data Simulator for the 80 km Ash Slurry Pipeline.

Simulates 17 fiber optic sensors placed every 5 km (0, 5, 10, ..., 80).
Each sensor produces vibration, light intensity, and temperature readings.

Leak events are injected randomly, causing spikes in nearby sensors
with intensity that decays with distance from the leak point.
"""

import random
import math
from datetime import datetime, timezone
from typing import Optional

# ─── Pipeline Configuration ──────────────────────────────────────────────────
PIPELINE_LENGTH_KM = 80
SENSOR_INTERVAL_KM = 5
NUM_SENSORS = PIPELINE_LENGTH_KM // SENSOR_INTERVAL_KM + 1  # 17 sensors

# ─── Normal Operation Baselines ──────────────────────────────────────────────
NORMAL_VIBRATION = 50.0
NORMAL_LIGHT = 800.0
NORMAL_TEMPERATURE = 45.0

# ─── Noise Ranges ────────────────────────────────────────────────────────────
VIBRATION_NOISE = 8.0
LIGHT_NOISE = 25.0
TEMP_NOISE = 3.0

# ─── Leak Event Configuration ────────────────────────────────────────────────
LEAK_PROBABILITY = 0.08  # 8% chance per simulation tick
LEAK_VIB_SPIKE = 90.0    # Additional vibration at leak epicenter
LEAK_LIGHT_DROP = 500.0  # Light intensity reduction at leak
LEAK_TEMP_SPIKE = 25.0   # Temperature increase at leak
LEAK_DECAY_RADIUS = 15.0 # km radius of leak effect


class PipelineSimulator:
    """
    Simulates sensor readings for the entire pipeline.
    Can inject leak events at random or specified positions.
    """

    def __init__(self):
        self.sensors = [
            {
                "sensor_id": i + 1,
                "name": f"FOS-{i + 1:03d}",
                "km_position": i * SENSOR_INTERVAL_KM,
            }
            for i in range(NUM_SENSORS)
        ]
        self.active_leak: Optional[dict] = None
        self.leak_counter = 0  # Ticks since leak started
        self.leak_duration = 0  # How long the leak lasts

    def get_sensor_list(self) -> list[dict]:
        """Return all sensor metadata."""
        return self.sensors

    def inject_leak(self, km_position: Optional[float] = None, severity_factor: float = 1.0):
        """Manually inject a leak at a given km position."""
        if km_position is None:
            km_position = random.uniform(2, PIPELINE_LENGTH_KM - 2)

        self.active_leak = {
            "km_position": round(km_position, 1),
            "severity_factor": severity_factor,
            "started_at": datetime.now(timezone.utc).isoformat(),
        }
        self.leak_counter = 0
        self.leak_duration = random.randint(5, 20)  # Lasts 5–20 ticks

    def _leak_effect(self, sensor_km: float) -> dict:
        """Calculate leak effect on a sensor based on distance from leak."""
        if self.active_leak is None:
            return {"vib_delta": 0, "light_delta": 0, "temp_delta": 0}

        distance = abs(sensor_km - self.active_leak["km_position"])
        if distance > LEAK_DECAY_RADIUS:
            return {"vib_delta": 0, "light_delta": 0, "temp_delta": 0}

        # Gaussian-like decay with distance
        decay = math.exp(-0.5 * (distance / (LEAK_DECAY_RADIUS / 3)) ** 2)
        factor = self.active_leak["severity_factor"] * decay

        return {
            "vib_delta": LEAK_VIB_SPIKE * factor,
            "light_delta": -LEAK_LIGHT_DROP * factor,
            "temp_delta": LEAK_TEMP_SPIKE * factor,
        }

    def generate_readings(self) -> list[dict]:
        """
        Generate one tick of sensor readings for all sensors.
        May randomly create or clear leak events.
        """
        # ── Random leak injection ──
        if self.active_leak is None and random.random() < LEAK_PROBABILITY:
            self.inject_leak()

        # ── Clear expired leaks ──
        if self.active_leak is not None:
            self.leak_counter += 1
            if self.leak_counter > self.leak_duration:
                self.active_leak = None
                self.leak_counter = 0

        timestamp = datetime.now(timezone.utc).isoformat()
        readings = []

        for sensor in self.sensors:
            km = sensor["km_position"]
            effect = self._leak_effect(km)

            # Base readings with Gaussian noise
            vibration = max(0, NORMAL_VIBRATION + random.gauss(0, VIBRATION_NOISE) + effect["vib_delta"])
            light = max(0, NORMAL_LIGHT + random.gauss(0, LIGHT_NOISE) + effect["light_delta"])
            temperature = max(0, NORMAL_TEMPERATURE + random.gauss(0, TEMP_NOISE) + effect["temp_delta"])

            # Occasional sensor noise spikes (not leaks)
            if random.random() < 0.02:
                vibration += random.uniform(10, 25)
            if random.random() < 0.01:
                light -= random.uniform(50, 100)

            readings.append({
                "sensor_id": sensor["sensor_id"],
                "sensor_name": sensor["name"],
                "km_position": km,
                "vibration": round(vibration, 2),
                "light_intensity": round(light, 2),
                "temperature": round(temperature, 2),
                "timestamp": timestamp,
            })

        return readings

    def get_active_leak(self) -> Optional[dict]:
        """Return info about the currently active simulated leak."""
        return self.active_leak


# Singleton simulator instance
pipeline_simulator = PipelineSimulator()
