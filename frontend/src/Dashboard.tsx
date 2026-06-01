// src/Dashboard.tsx

import React from 'react';
// Import your mock data
import mockData from './mockData.json';

// A simple component to display one patient's vitals
const PatientVital = ({ patient }: { patient: any }) => (
  <div style={{ border: '1px solid gray', margin: '10px', padding: '10px' }}>
    <h3>{patient.profile.name}</h3>
    <p>Condition: {patient.profile.condition}</p>
    <hr />
    <p><strong>Heart Rate:</strong> {patient.vitals.heartRate} bpm</p>
    <p><strong>SpO2:</strong> {patient.vitals.spO2} %</p>
    <p><strong>Temp:</strong> {patient.vitals.temperature} °C</p>
    <p><strong>Status:</strong> {patient.vitals.status}</p>
  </div>
);

const Dashboard = () => {
  // We will pretend we are an 'admin' and can see all patients
  // We get the *values* (the patient objects) from our imported data
  const allPatients = Object.values(mockData);

  return (
    <div>
      <h2>Admin Dashboard</h2>
      {allPatients.map((patient, index) => (
        <PatientVital key={index} patient={patient} />
      ))}
    </div>
  );
};

export default Dashboard;