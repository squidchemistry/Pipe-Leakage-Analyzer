import { useState, useEffect, useCallback, useRef } from 'react';
import PipelineMap from './components/PipelineMap';
import SensorCard from './components/SensorCard';
import AlertPanel from './components/AlertPanel';
import RealTimeGraph from './components/RealTimeGraph';
import {
  fetchPipelineStatus,
  fetchAlerts,
  fetchSensorHistory,
  createWebSocket,
  injectLeak,
} from './api/client';
import './App.css';

function App() {
  const [status, setStatus] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [sensorHistory, setSensorHistory] = useState([]);
  const [selectedSensor, setSelectedSensor] = useState(null);
  const [wsConnected, setWsConnected] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const wsRef = useRef(null);

  // ─── Initial data fetch ──────────────────────────────────────────
  const loadInitialData = useCallback(async () => {
    try {
      setLoading(true);
      const [statusData, alertsData, historyData] = await Promise.all([
        fetchPipelineStatus(),
        fetchAlerts(50),
        fetchSensorHistory(null, 1, 500),
      ]);
      setStatus(statusData);
      setAlerts(alertsData);
      setSensorHistory(historyData);
      setError(null);
    } catch (err) {
      setError('Unable to connect to backend. Make sure the server is running on port 8000.');
      console.error('Load error:', err);
    } finally {
      setLoading(false);
    }
  }, []);

  // ─── WebSocket handling ──────────────────────────────────────────
  useEffect(() => {
    loadInitialData();

    const ws = createWebSocket((message) => {
      setWsConnected(true);

      if (message.type === 'sensor_update') {
        // Update sensor history with new readings
        setSensorHistory(prev => {
          const newReadings = message.data.map(d => ({
            sensor_id: d.sensor_id,
            vibration: d.vibration,
            light_intensity: d.light_intensity,
            temperature: d.temperature,
            timestamp: d.timestamp,
          }));
          return [...newReadings, ...prev].slice(0, 1000);
        });

        // Update sensor status from readings
        setStatus(prev => {
          if (!prev) return prev;
          const updatedSensors = prev.sensors.map(s => {
            const reading = message.data.find(d => d.sensor_id === s.id);
            if (reading) {
              return {
                ...s,
                latest_reading: {
                  vibration: reading.vibration,
                  light_intensity: reading.light_intensity,
                  temperature: reading.temperature,
                  timestamp: reading.timestamp,
                },
              };
            }
            return s;
          });

          return {
            ...prev,
            sensors: updatedSensors,
            active_leak: message.active_leak,
          };
        });

        // Add new alerts
        if (message.alerts && message.alerts.length > 0) {
          setAlerts(prev => [...message.alerts, ...prev].slice(0, 200));

          // Update sensor statuses for alerts
          setStatus(prev => {
            if (!prev) return prev;
            const alertSensorIds = new Set(message.alerts.map(a => a.sensor_id));
            const updatedSensors = prev.sensors.map(s => {
              if (alertSensorIds.has(s.id)) {
                const alert = message.alerts.find(a => a.sensor_id === s.id);
                const newStatus = alert.severity === 'critical' || alert.severity === 'high'
                  ? 'critical' : alert.severity === 'medium' ? 'warning' : s.status;
                return { ...s, status: newStatus };
              }
              return s;
            });
            return {
              ...prev,
              sensors: updatedSensors,
              total_alerts: prev.total_alerts + message.alerts.length,
              unacknowledged_alerts: prev.unacknowledged_alerts + message.alerts.length,
              warning_sensors: updatedSensors.filter(s => s.status === 'warning').length,
              critical_sensors: updatedSensors.filter(s => s.status === 'critical').length,
              active_sensors: updatedSensors.filter(s => s.status === 'active').length,
            };
          });
        }
      }

      if (message.type === 'alert') {
        setAlerts(prev => [message.data, ...prev].slice(0, 200));
      }
    });

    wsRef.current = ws;

    // Periodic status refresh
    const interval = setInterval(async () => {
      try {
        const statusData = await fetchPipelineStatus();
        setStatus(statusData);
      } catch (e) {
        // ignore
      }
    }, 10000);

    return () => {
      if (wsRef.current) wsRef.current.close();
      clearInterval(interval);
    };
  }, [loadInitialData]);

  // ─── Inject leak handler ────────────────────────────────────────
  const handleInjectLeak = async () => {
    const km = Math.round(Math.random() * 75 + 2.5);
    try {
      await injectLeak(km);
    } catch (err) {
      console.error('Inject leak failed:', err);
    }
  };

  // ─── Alert acknowledgement ──────────────────────────────────────
  const handleAlertAck = (alertId) => {
    setAlerts(prev => prev.map(a =>
      a.id === alertId ? { ...a, acknowledged: true } : a
    ));
  };

  // ─── Sensor selection ───────────────────────────────────────────
  const handleSensorClick = (sensor) => {
    setSelectedSensor(prev => prev?.id === sensor.id ? null : sensor);
  };

  // ─── Computed stats ─────────────────────────────────────────────
  const stats = status ? {
    totalSensors: status.total_sensors,
    activeSensors: status.active_sensors,
    warningSensors: status.warning_sensors,
    criticalSensors: status.critical_sensors,
    totalAlerts: status.total_alerts,
    unackAlerts: status.unacknowledged_alerts,
  } : null;

  // ─── Loading state ─────────────────────────────────────────────
  if (loading) {
    return (
      <div className="app">
        <div className="loading" style={{ height: '100vh' }}>
          <div className="loading__spinner" />
          <span>Connecting to pipeline monitoring system...</span>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="app">
        <div className="loading" style={{ height: '100vh', flexDirection: 'column' }}>
          <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>🔌</div>
          <div style={{ color: 'var(--accent-red)', fontSize: '1.1rem', fontWeight: 600 }}>
            Connection Failed
          </div>
          <div style={{ color: 'var(--text-muted)', fontSize: '0.85rem', maxWidth: '400px', textAlign: 'center', marginTop: '0.5rem' }}>
            {error}
          </div>
          <button
            onClick={loadInitialData}
            style={{
              marginTop: '1.5rem',
              padding: '10px 24px',
              background: 'var(--gradient-primary)',
              border: 'none',
              borderRadius: '8px',
              color: 'white',
              cursor: 'pointer',
              fontFamily: 'var(--font-sans)',
              fontWeight: 600,
            }}
          >
            Retry Connection
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="app">
      {/* ─── Header ─── */}
      <header className="header">
        <div className="header__brand">
          <div className="header__icon">🔬</div>
          <div>
            <div className="header__title">Pipeline Leak Analyzer</div>
            <div className="header__subtitle">Fiber Optic Monitoring • 80 km Ash Slurry Pipeline</div>
          </div>
        </div>
        <div className="header__status">
          <div className={`connection-badge ${wsConnected ? 'connection-badge--connected' : 'connection-badge--disconnected'}`}>
            <div className={`header__dot ${wsConnected ? 'header__dot--active' : 'header__dot--error'}`} />
            {wsConnected ? 'Live' : 'Offline'}
          </div>
          <button className="inject-btn" onClick={handleInjectLeak}>
            💥 Simulate Leak
          </button>
        </div>
      </header>

      {/* ─── Main Content ─── */}
      <main className="main">
        {/* Stats Bar */}
        {stats && (
          <div className="stats-bar">
            <div className="stat-card">
              <div className="stat-card__icon stat-card__icon--blue">📡</div>
              <div className="stat-card__info">
                <div className="stat-card__value">{stats.totalSensors}</div>
                <div className="stat-card__label">Total Sensors</div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-card__icon stat-card__icon--green">✅</div>
              <div className="stat-card__info">
                <div className="stat-card__value">{stats.activeSensors}</div>
                <div className="stat-card__label">Active</div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-card__icon stat-card__icon--yellow">⚠️</div>
              <div className="stat-card__info">
                <div className="stat-card__value">{stats.warningSensors}</div>
                <div className="stat-card__label">Warning</div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-card__icon stat-card__icon--red">🔴</div>
              <div className="stat-card__info">
                <div className="stat-card__value">{stats.criticalSensors}</div>
                <div className="stat-card__label">Critical</div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-card__icon stat-card__icon--purple">🔔</div>
              <div className="stat-card__info">
                <div className="stat-card__value">{stats.totalAlerts}</div>
                <div className="stat-card__label">Total Alerts</div>
              </div>
            </div>
            <div className="stat-card">
              <div className="stat-card__icon stat-card__icon--cyan">📏</div>
              <div className="stat-card__info">
                <div className="stat-card__value">80 km</div>
                <div className="stat-card__label">Pipeline Length</div>
              </div>
            </div>
          </div>
        )}

        {/* Pipeline Visualization */}
        <div className="panel">
          <div className="panel__header">
            <div className="panel__title">🔗 Pipeline Overview</div>
            {status?.active_leak && (
              <span style={{
                fontSize: '0.75rem',
                color: 'var(--accent-red)',
                fontWeight: 600,
                animation: 'pulse 1s infinite',
              }}>
                ⚠ Active Leak at {status.active_leak.km_position} km
              </span>
            )}
          </div>
          <PipelineMap
            sensors={status?.sensors || []}
            activeLeak={status?.active_leak}
            onSensorClick={handleSensorClick}
          />
        </div>

        {/* Dashboard Grid */}
        <div className="dashboard-grid">
          <div className="dashboard-left">
            {/* Real-time Charts */}
            <div className="panel">
              <div className="panel__header">
                <div className="panel__title">
                  📊 Real-Time Readings
                  {selectedSensor && (
                    <span style={{ fontSize: '0.75rem', color: 'var(--accent-cyan)', marginLeft: '8px' }}>
                      — {selectedSensor.name} ({selectedSensor.km_position} km)
                    </span>
                  )}
                </div>
                {selectedSensor && (
                  <button
                    onClick={() => setSelectedSensor(null)}
                    style={{
                      padding: '3px 10px',
                      fontSize: '0.7rem',
                      background: 'transparent',
                      border: '1px solid var(--border-color)',
                      borderRadius: '4px',
                      color: 'var(--text-muted)',
                      cursor: 'pointer',
                    }}
                  >
                    Show All
                  </button>
                )}
              </div>
              <div className="panel__body">
                <RealTimeGraph
                  data={sensorHistory}
                  selectedSensorId={selectedSensor?.id}
                />
              </div>
            </div>

            {/* Sensor Cards Grid */}
            <div className="panel">
              <div className="panel__header">
                <div className="panel__title">📡 Sensor Nodes</div>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                  Click to filter graph
                </span>
              </div>
              <div className="panel__body">
                <div className="sensor-cards">
                  {(status?.sensors || []).map(sensor => (
                    <SensorCard
                      key={sensor.id}
                      sensor={sensor}
                      onClick={handleSensorClick}
                    />
                  ))}
                </div>
              </div>
            </div>
          </div>

          {/* Right Panel — Alerts */}
          <div className="dashboard-right">
            <div className="panel" style={{ flex: 1 }}>
              <div className="panel__header">
                <div className="panel__title">🚨 Alerts</div>
                <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>
                  {alerts.filter(a => !a.acknowledged).length} unread
                </span>
              </div>
              <div className="panel__body">
                <AlertPanel
                  alerts={alerts.filter(a => !a.acknowledged).slice(0, 30)}
                  onAlertAcknowledged={handleAlertAck}
                />
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
