import { useState } from 'react';

export default function PipelineMap({ sensors, activeLeak, onSensorClick }) {
  const [hoveredSensor, setHoveredSensor] = useState(null);
  const pipelineLength = 80;

  const getStatusClass = (status) => {
    switch (status) {
      case 'critical': return 'pipeline-sensor--critical';
      case 'warning': return 'pipeline-sensor--warning';
      default: return 'pipeline-sensor--active';
    }
  };

  const leakPosition = activeLeak
    ? `${(activeLeak.km_position / pipelineLength) * 100}%`
    : null;

  return (
    <div className="pipeline-map">
      <div className="pipeline-track">
        <div className="pipeline-line" />
        <div className="pipeline-line-active" />

        {/* Leak marker */}
        {activeLeak && (
          <div className="leak-marker" style={{ left: leakPosition }}>
            <span className="leak-marker__icon">⚠️</span>
            <span className="leak-marker__label">{activeLeak.km_position} km</span>
          </div>
        )}

        {/* Sensor nodes */}
        <div className="pipeline-sensors">
          {sensors.map((sensor) => (
            <div
              key={sensor.id}
              className={`pipeline-sensor ${getStatusClass(sensor.status)}`}
              onMouseEnter={() => setHoveredSensor(sensor.id)}
              onMouseLeave={() => setHoveredSensor(null)}
              onClick={() => onSensorClick && onSensorClick(sensor)}
            >
              {hoveredSensor === sensor.id && (
                <div className="pipeline-sensor__tooltip">
                  <strong>{sensor.name}</strong><br />
                  <span>{sensor.km_position} km • {sensor.status}</span>
                  {sensor.latest_reading && (
                    <>
                      <br />
                      <span>
                        Vib: {sensor.latest_reading.vibration?.toFixed(1)} |
                        Light: {sensor.latest_reading.light_intensity?.toFixed(0)} |
                        Temp: {sensor.latest_reading.temperature?.toFixed(1)}°C
                      </span>
                    </>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      {/* KM labels */}
      <div className="pipeline-km-labels">
        {sensors.map((sensor) => (
          <span key={sensor.id} className="pipeline-km-label">
            {sensor.km_position}
          </span>
        ))}
      </div>
    </div>
  );
}
