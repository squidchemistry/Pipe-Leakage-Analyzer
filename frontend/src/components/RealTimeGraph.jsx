import { useState, useMemo } from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
  ReferenceLine, Area, AreaChart
} from 'recharts';

const TABS = [
  { key: 'vibration', label: 'Vibration', color: '#3b82f6', baseline: 50 },
  { key: 'light_intensity', label: 'Light Intensity', color: '#06b6d4', baseline: 800 },
  { key: 'temperature', label: 'Temperature', color: '#f59e0b', baseline: 45 },
];

export default function RealTimeGraph({ data, selectedSensorId }) {
  const [activeTab, setActiveTab] = useState('vibration');

  const tabConfig = TABS.find(t => t.key === activeTab);

  const chartData = useMemo(() => {
    if (!data || data.length === 0) return [];

    let filtered = data;
    if (selectedSensorId) {
      filtered = data.filter(d => d.sensor_id === selectedSensorId);
    }

    // Take last 50 readings, reversed to show chronological
    return filtered
      .slice(0, 50)
      .reverse()
      .map((item, idx) => ({
        idx,
        time: new Date(item.timestamp).toLocaleTimeString([], {
          hour: '2-digit', minute: '2-digit', second: '2-digit'
        }),
        value: item[activeTab],
        sensor_id: item.sensor_id,
      }));
  }, [data, activeTab, selectedSensorId]);

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div style={{
          background: '#1a1f35',
          border: '1px solid rgba(255,255,255,0.1)',
          borderRadius: '8px',
          padding: '10px 14px',
          fontSize: '0.78rem',
        }}>
          <div style={{ color: '#8892a8', marginBottom: '4px' }}>{payload[0]?.payload?.time}</div>
          <div style={{ color: tabConfig.color, fontWeight: 600, fontFamily: 'JetBrains Mono' }}>
            {tabConfig.label}: {payload[0]?.value?.toFixed(2)}
          </div>
          {payload[0]?.payload?.sensor_id && (
            <div style={{ color: '#5c6478', fontSize: '0.7rem', marginTop: '2px' }}>
              Sensor #{payload[0].payload.sensor_id}
            </div>
          )}
        </div>
      );
    }
    return null;
  };

  return (
    <div>
      <div className="chart-tabs" style={{ marginBottom: '1rem' }}>
        {TABS.map(tab => (
          <button
            key={tab.key}
            className={`chart-tab ${activeTab === tab.key ? 'chart-tab--active' : ''}`}
            onClick={() => setActiveTab(tab.key)}
            style={activeTab === tab.key ? { background: tab.color, borderColor: tab.color } : {}}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="chart-container">
        {chartData.length === 0 ? (
          <div className="empty-state">
            <div className="empty-state__icon">📊</div>
            <div>Waiting for sensor data...</div>
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
              <defs>
                <linearGradient id={`grad-${activeTab}`} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor={tabConfig.color} stopOpacity={0.3} />
                  <stop offset="95%" stopColor={tabConfig.color} stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="rgba(255,255,255,0.04)" strokeDasharray="3 3" />
              <XAxis
                dataKey="time"
                tick={{ fill: '#5c6478', fontSize: 10 }}
                tickLine={false}
                axisLine={{ stroke: 'rgba(255,255,255,0.06)' }}
                interval="preserveStartEnd"
              />
              <YAxis
                tick={{ fill: '#5c6478', fontSize: 10 }}
                tickLine={false}
                axisLine={{ stroke: 'rgba(255,255,255,0.06)' }}
                domain={['auto', 'auto']}
              />
              <Tooltip content={<CustomTooltip />} />
              <ReferenceLine
                y={tabConfig.baseline}
                stroke={tabConfig.color}
                strokeDasharray="6 4"
                strokeOpacity={0.4}
                label={{
                  value: 'Baseline',
                  fill: '#5c6478',
                  fontSize: 10,
                  position: 'insideTopRight',
                }}
              />
              <Area
                type="monotone"
                dataKey="value"
                stroke={tabConfig.color}
                strokeWidth={2}
                fill={`url(#grad-${activeTab})`}
                dot={false}
                activeDot={{ r: 4, stroke: tabConfig.color, strokeWidth: 2, fill: '#0a0e1a' }}
              />
            </AreaChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
