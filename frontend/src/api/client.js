// In dev mode: direct to backend. In production: nginx proxies /api/* → backend
const isDev = import.meta.env.DEV;
const API_BASE = isDev ? 'http://localhost:8000' : '/api';
const WS_PROTOCOL = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
const WS_BASE = isDev ? 'ws://localhost:8000' : `${WS_PROTOCOL}//${window.location.host}`;


export async function fetchPipelineStatus() {
  const res = await fetch(`${API_BASE}/pipeline-status`);
  if (!res.ok) throw new Error('Failed to fetch pipeline status');
  return res.json();
}

export async function fetchAlerts(limit = 50, unacknowledgedOnly = false) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (unacknowledgedOnly) params.append('unacknowledged_only', 'true');
  const res = await fetch(`${API_BASE}/alerts?${params}`);
  if (!res.ok) throw new Error('Failed to fetch alerts');
  return res.json();
}

export async function fetchSensorHistory(sensorId = null, hours = 1, limit = 200) {
  const params = new URLSearchParams({ hours: String(hours), limit: String(limit) });
  if (sensorId) params.append('sensor_id', String(sensorId));
  const res = await fetch(`${API_BASE}/sensor-history?${params}`);
  if (!res.ok) throw new Error('Failed to fetch sensor history');
  return res.json();
}

export async function fetchSensors() {
  const res = await fetch(`${API_BASE}/sensors`);
  if (!res.ok) throw new Error('Failed to fetch sensors');
  return res.json();
}

export async function acknowledgeAlert(alertId) {
  const res = await fetch(`${API_BASE}/alerts/${alertId}/acknowledge`, { method: 'PUT' });
  if (!res.ok) throw new Error('Failed to acknowledge alert');
  return res.json();
}

export async function injectLeak(km = null) {
  const params = km !== null ? `?km_position=${km}` : '';
  const res = await fetch(`${API_BASE}/simulator/inject-leak${params}`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to inject leak');
  return res.json();
}

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/health`);
  if (!res.ok) throw new Error('Backend not reachable');
  return res.json();
}

export function createWebSocket(onMessage) {
  const ws = new WebSocket(`${WS_BASE}/ws`);

  ws.onopen = () => {
    console.log('✅ WebSocket connected');
  };

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      onMessage(data);
    } catch (err) {
      console.error('WebSocket parse error:', err);
    }
  };

  ws.onclose = () => {
    console.log('🔌 WebSocket disconnected. Reconnecting in 3s...');
    setTimeout(() => createWebSocket(onMessage), 3000);
  };

  ws.onerror = (err) => {
    console.error('WebSocket error:', err);
  };

  return ws;
}
