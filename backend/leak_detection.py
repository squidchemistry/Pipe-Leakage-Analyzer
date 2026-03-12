"""
Leak Detection Engine for Fiber Optic Pipeline Monitoring.

Implements two detection strategies:
  1. Threshold-based anomaly detection (primary)
  2. Isolation Forest ML anomaly detection (optional/enhanced)

The engine analyses vibration, light intensity, and temperature readings
from sensors distributed every 5 km along the 80 km pipeline.
"""

import numpy as np
from sklearn.ensemble import IsolationForest
from typing import Optional
from datetime import datetime, timezone

# ─── Baseline Constants (calibrated for normal ash slurry flow) ───────────────
BASELINE_VIBRATION = 50.0        # Normal vibration level
BASELINE_LIGHT_INTENSITY = 800.0  # Normal light intensity (arbitrary units)
BASELINE_TEMPERATURE = 45.0       # Normal pipeline temperature (°C)

# ─── Threshold Multipliers ───────────────────────────────────────────────────
VIBRATION_SPIKE_THRESHOLD = 1.8    # 80% above baseline → warning
VIBRATION_CRITICAL_THRESHOLD = 2.5 # 150% above baseline → critical
LIGHT_DROP_THRESHOLD = 0.5         # 50% below baseline → warning
LIGHT_CRITICAL_THRESHOLD = 0.3     # 70% below baseline → critical
TEMP_SPIKE_THRESHOLD = 1.4         # 40% above baseline → warning
TEMP_CRITICAL_THRESHOLD = 1.8      # 80% above baseline → critical


def classify_severity(vibration: float, light_intensity: float, temperature: float) -> Optional[str]:
    """
    Classify the severity of a potential leak based on sensor readings.
    Returns None if readings are normal.
    
    Severity levels:
      - low: Minor deviation, could be noise
      - medium: Significant deviation, likely leak
      - high: Major deviation, definite leak
      - critical: Extreme deviation, dangerous leak
    """
    score = 0.0

    # ── Vibration analysis ──
    vib_ratio = vibration / BASELINE_VIBRATION
    if vib_ratio >= VIBRATION_CRITICAL_THRESHOLD:
        score += 3.0
    elif vib_ratio >= VIBRATION_SPIKE_THRESHOLD:
        score += 1.5

    # ── Light intensity analysis (drops indicate fiber disturbance) ──
    light_ratio = light_intensity / BASELINE_LIGHT_INTENSITY
    if light_ratio <= LIGHT_CRITICAL_THRESHOLD:
        score += 3.0
    elif light_ratio <= LIGHT_DROP_THRESHOLD:
        score += 1.5

    # ── Temperature analysis ──
    temp_ratio = temperature / BASELINE_TEMPERATURE
    if temp_ratio >= TEMP_CRITICAL_THRESHOLD:
        score += 2.0
    elif temp_ratio >= TEMP_SPIKE_THRESHOLD:
        score += 1.0

    # ── Severity classification ──
    if score >= 6.0:
        return "critical"
    elif score >= 4.0:
        return "high"
    elif score >= 2.0:
        return "medium"
    elif score >= 1.0:
        return "low"

    return None


def detect_leak(
    sensor_id: int,
    vibration: float,
    light_intensity: float,
    temperature: float,
    km_position: float,
    timestamp: Optional[str] = None,
) -> dict:
    """
    Primary leak detection using threshold-based anomaly detection.

    Returns a dictionary with detection results:
    {
        "leak_detected": bool,
        "location_km": float,
        "severity": str | None,
        "sensor_id": int,
        "details": dict
    }
    """
    severity = classify_severity(vibration, light_intensity, temperature)

    vib_deviation = abs(vibration - BASELINE_VIBRATION) / BASELINE_VIBRATION * 100
    light_deviation = abs(light_intensity - BASELINE_LIGHT_INTENSITY) / BASELINE_LIGHT_INTENSITY * 100
    temp_deviation = abs(temperature - BASELINE_TEMPERATURE) / BASELINE_TEMPERATURE * 100

    return {
        "leak_detected": severity is not None,
        "location_km": km_position,
        "severity": severity,
        "sensor_id": sensor_id,
        "timestamp": timestamp or datetime.now(timezone.utc).isoformat(),
        "details": {
            "vibration": vibration,
            "vibration_deviation_pct": round(vib_deviation, 2),
            "light_intensity": light_intensity,
            "light_deviation_pct": round(light_deviation, 2),
            "temperature": temperature,
            "temp_deviation_pct": round(temp_deviation, 2),
        }
    }


# ─── Machine Learning Enhanced Detection ─────────────────────────────────────

class MLLeakDetector:
    """
    Isolation Forest based anomaly detector.
    Learns the pattern of normal sensor data and flags outliers as potential leaks.
    """

    def __init__(self, contamination: float = 0.05):
        self.model = IsolationForest(
            n_estimators=200,
            contamination=contamination,
            random_state=42,
            n_jobs=-1,
        )
        self.is_trained = False
        self.training_samples = 0

    def train(self, data: np.ndarray):
        """
        Train on historical normal sensor data.
        data shape: (n_samples, 3) → [vibration, light_intensity, temperature]
        """
        if len(data) < 50:
            raise ValueError("Need at least 50 samples to train the model")
        self.model.fit(data)
        self.is_trained = True
        self.training_samples = len(data)

    def predict(self, vibration: float, light_intensity: float, temperature: float) -> dict:
        """
        Predict if a reading is anomalous.
        Returns: {"is_anomaly": bool, "anomaly_score": float}
        """
        if not self.is_trained:
            return {"is_anomaly": False, "anomaly_score": 0.0, "error": "Model not trained"}

        sample = np.array([[vibration, light_intensity, temperature]])
        prediction = self.model.predict(sample)[0]
        score = self.model.score_samples(sample)[0]

        return {
            "is_anomaly": prediction == -1,
            "anomaly_score": round(float(score), 4),
        }


# Singleton ML detector instance
ml_detector = MLLeakDetector()


def generate_training_data(n_samples: int = 1000) -> np.ndarray:
    """Generate synthetic normal operation data for ML model training."""
    rng = np.random.default_rng(42)
    vibration = rng.normal(BASELINE_VIBRATION, 5, n_samples)
    light = rng.normal(BASELINE_LIGHT_INTENSITY, 30, n_samples)
    temperature = rng.normal(BASELINE_TEMPERATURE, 3, n_samples)
    return np.column_stack([vibration, light, temperature])
