// src/VitalsChart.tsx
// BANDWIDTH FIX: This chart NO LONGER reads /history from Firebase.
// Instead, it receives live vitals as a prop from PatientDashboard
// and maintains a rolling in-memory buffer of the last 30 readings.
// Zero extra Firebase bandwidth — the /vitals node is already being listened
// to by PatientDashboard, so we just reuse that data here.

import React, { useState, useEffect, useRef } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer } from 'recharts';
import { format } from 'date-fns';

const MAX_POINTS = 30; // Keep last 30 readings in memory

// Shape of a single chart data point
interface ChartPoint {
  time: string;
  heartRate: number;
  spo2: number;
  temperature: number;
  weight: number;
}

// Props: live vitals snapshot passed down from PatientDashboard
interface VitalsChartProps {
  patientId: string | undefined;
  liveVitals: {
    heartRate: number;
    spo2: number;
    temperature: number;
    weight: number;
    timestamp: number;
  } | null;
}

const VitalsChart: React.FC<VitalsChartProps> = ({ patientId, liveVitals }) => {
  // In-memory rolling buffer — lives only in React state, never touches Firebase
  const [chartData, setChartData] = useState<ChartPoint[]>([]);
  const lastTimestampRef = useRef<number>(0);

  useEffect(() => {
    // Reset chart when patient changes
    setChartData([]);
    lastTimestampRef.current = 0;
  }, [patientId]);

  useEffect(() => {
    if (!liveVitals || !liveVitals.timestamp) return;

    // Deduplicate: only append if this is a genuinely new reading
    if (liveVitals.timestamp === lastTimestampRef.current) return;
    lastTimestampRef.current = liveVitals.timestamp;

    const newPoint: ChartPoint = {
      time: format(new Date(liveVitals.timestamp), 'HH:mm:ss'),
      heartRate: liveVitals.heartRate,
      spo2: liveVitals.spo2,
      temperature: liveVitals.temperature,
      weight: liveVitals.weight,
    };

    setChartData(prev => {
      // Add new point and keep only the last MAX_POINTS
      const updated = [...prev, newPoint];
      if (updated.length > MAX_POINTS) updated.shift();
      return updated;
    });
  }, [liveVitals]);

  if (chartData.length === 0) {
    return <p style={{ color: '#888', textAlign: 'center', padding: '20px' }}>Waiting for live data...</p>;
  }

  return (
    <div style={{ width: '100%', height: 300 }}>
      <h4 style={{ textAlign: 'center', marginBottom: '10px' }}>Live Vitals (Last {chartData.length} Readings)</h4>
      <ResponsiveContainer>
        <LineChart data={chartData}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="time" tick={{ fontSize: 11 }} />
          <YAxis yAxisId="left" label={{ value: 'BPM / % / °C', angle: -90, position: 'insideLeft', fontSize: 11 }} />
          <YAxis yAxisId="right" orientation="right" label={{ value: 'Grams (g)', angle: 90, position: 'insideRight', fontSize: 11 }} />
          <Tooltip />
          <Legend />
          <Line yAxisId="left" type="monotone" dataKey="heartRate" stroke="#d9534f" name="Heart Rate (bpm)" dot={false} />
          <Line yAxisId="left" type="monotone" dataKey="spo2" stroke="#0275d8" name="SpO2 (%)" dot={false} />
          <Line yAxisId="left" type="monotone" dataKey="temperature" stroke="#f0ad4e" name="Temp (°C)" dot={false} />
          <Line yAxisId="right" type="monotone" dataKey="weight" stroke="#5cb85c" name="IV Level (g)" dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
};

export default VitalsChart;
