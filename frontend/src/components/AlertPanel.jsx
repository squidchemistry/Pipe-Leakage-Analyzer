import { acknowledgeAlert } from '../api/client';

export default function AlertPanel({ alerts, onAlertAcknowledged }) {
  const formatTime = (ts) => {
    if (!ts) return '';
    const d = new Date(ts);
    return d.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  };

  const handleAck = async (alertId) => {
    try {
      await acknowledgeAlert(alertId);
      if (onAlertAcknowledged) onAlertAcknowledged(alertId);
    } catch (err) {
      console.error('Failed to acknowledge:', err);
    }
  };

  if (!alerts || alerts.length === 0) {
    return (
      <div className="empty-state">
        <div className="empty-state__icon">🛡️</div>
        <div>No active alerts</div>
        <div style={{ fontSize: '0.72rem', marginTop: '4px' }}>Pipeline is operating normally</div>
      </div>
    );
  }

  return (
    <div className="alert-list">
      {alerts.map((alert, idx) => (
        <div key={alert.id || idx} className={`alert-item alert-item--${alert.severity}`}>
          <div className="alert-item__header">
            <span className={`alert-item__severity alert-item__severity--${alert.severity}`}>
              {alert.severity}
            </span>
            <span className="alert-item__time">{formatTime(alert.created_at)}</span>
          </div>
          <div className="alert-item__message">
            {alert.message || `Leak detected near ${alert.leak_location} km`}
          </div>
          <div className="alert-item__location">
            📍 {alert.leak_location} km — Sensor #{alert.sensor_id}
          </div>
          {!alert.acknowledged && (
            <button
              className="alert-item__ack-btn"
              onClick={() => handleAck(alert.id)}
            >
              ✓ Acknowledge
            </button>
          )}
        </div>
      ))}
    </div>
  );
}
