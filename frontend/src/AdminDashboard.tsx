// src/AdminDashboard.tsx
import React, { useState, useEffect } from 'react';
import { ref, onValue } from 'firebase/database';
import { db, auth } from './firebaseConfig';
import { Link, useNavigate } from 'react-router-dom';
import { signOut } from 'firebase/auth';
import './AdminDashboard.css';

interface PatientSummary {
  id: string;
  name: string;
  status: string;
}

const AdminDashboard = () => {
  const [patients, setPatients] = useState<PatientSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    const patientsRef = ref(db, 'patients/');
    const unsubscribe = onValue(patientsRef, (snapshot) => {
      const data = snapshot.val();
      if (data) {
        const patientList: PatientSummary[] = Object.keys(data).map((key) => ({
          id: key,
          name: data[key].profile ? data[key].profile.name : "Unknown",
          status: data[key].vitals ? data[key].vitals.status : "Unknown",
        }));
        setPatients(patientList);
      }
      setLoading(false);
    });

    return () => unsubscribe();
  }, []);

  const handleLogout = async () => {
    await signOut(auth);
    navigate('/login');
  };

  if (loading) return (
    <div className="loading-screen"><div className="spinner"></div><p>Loading Admin Panel...</p></div>
  );

  return (
    <div className="app-container">
      {/* Reusing Top Nav from PatientDashboard (can be componentized, but keeping inline for speed) */}
      <nav className="top-nav">
        <div className="nav-brand">
          <h1>MediSense <span className="brand-highlight">Admin</span></h1>
        </div>
        <div className="nav-actions">
          <button onClick={handleLogout} className="btn-logout">Log Out</button>
        </div>
      </nav>

      <main className="admin-dashboard">
        <div className="admin-header">
          <h2>Patient Monitoring List</h2>
          <p>Real-time oversight of all registered patients</p>
        </div>

        <div className="patient-list-container">
          {patients.map((patient) => (
            <Link
              to={`/patient/${patient.id}`}
              key={patient.id}
              className={`patient-card status-${patient.status}`}
            >
              <h3>{patient.name}</h3>
              <span className="status-badge-admin">{patient.status}</span>
              <div className="card-actions">View Dashboard →</div>
            </Link>
          ))}
        </div>
      </main>
    </div>
  );
};

export default AdminDashboard;
