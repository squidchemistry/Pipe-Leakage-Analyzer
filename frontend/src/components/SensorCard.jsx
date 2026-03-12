export default function SensorCard({ sensor, onClick }) {
  const statusClass = `sensor-card--${sensor.status || 'active'}`;
  const statusDotClass = `sensor-card__status--${sensor.status || 'active'}`;
  const reading = sensor.latest_reading;

  return (
    <div className={`sensor-card ${statusClass}`} onClick={() => onClick && onClick(sensor)}>
      <div className="sensor-card__header">
        <span className="sensor-card__name">{sensor.name}</span>
        <div className={`sensor-card__status ${statusDotClass}`} />
      </div>
      <div className="sensor-card__km">📍 {sensor.km_position} km</div>
      {reading && (
        <div className="sensor-card__readings">
          <div className="sensor-card__reading">
            <span className="sensor-card__reading-label">Vibration</span>
            <span className="sensor-card__reading-value">{reading.vibration?.toFixed(1)}</span>
          </div>
          <div className="sensor-card__reading">
            <span className="sensor-card__reading-label">Light</span>
            <span className="sensor-card__reading-value">{reading.light_intensity?.toFixed(0)}</span>
          </div>
          <div className="sensor-card__reading">
            <span className="sensor-card__reading-label">Temp</span>
            <span className="sensor-card__reading-value">{reading.temperature?.toFixed(1)}°C</span>
          </div>
        </div>
      )}
    </div>
  );
}
