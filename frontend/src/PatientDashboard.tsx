import React, { useState, useEffect, useRef } from 'react';
import { ref, onValue, set } from 'firebase/database';
import { db, auth } from './firebaseConfig';
import { signOut } from 'firebase/auth';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from './AuthContext';
import { format } from 'date-fns';
import { getGeminiAnalysis } from './gemini';
import VitalsChart from './VitalsChart';
import './PatientDashboard.css';

// --- Configuration ---
const ALERT_COOLDOWN_MS = 15000;
const GEMINI_THROTTLE_MS = 30000;

interface VitalsData {
    heartRate: number;
    spo2: number;
    temperature: number;
    activity: number;
    weight: number;
    timestamp: number;
    status: "Normal" | "Anomaly" | string;
    anomalyReason?: string;
}

interface PatientData {
    profile: { name: string; age: number; condition: string; };
    vitals: VitalsData;
}

type AIAnalysisState = "idle" | "loading" | "success" | "error";

const PatientDashboard = () => {
    const [patient, setPatient] = useState<PatientData | null>(null);
    const [loading, setLoading] = useState(true);

    // --- Sticky Alert State ---
    const [isAlertVisible, setIsAlertVisible] = useState(false);
    const [analysis, setAnalysis] = useState<string>("");
    const [analysisState, setAnalysisState] = useState<AIAnalysisState>("idle");

    const { role, currentUser } = useAuth();
    const { patientId: urlPatientId } = useParams();
    const navigate = useNavigate();

    // --- PATIENT MAPPING LOGIC ---
    let patientId = "patient_abc_123";

    if (role === 'admin') {
        patientId = urlPatientId || "patient_abc_123";
    } else if (currentUser?.email === "jpranjal696@gmail.com") {
        patientId = "patient_xyz_789";
    } else if (currentUser?.email?.startsWith("vaishnavikhadangle")) {
        patientId = "patient_abc_123";
    }

    const lastAnomalyTimestampRef = useRef<number | null>(null);
    const lastGeminiCallTimestampRef = useRef<number>(0);
    const alertTimeoutRef = useRef<NodeJS.Timeout | null>(null);

    const handleLogout = async () => {
        try {
            // Clear active session on logout so hardware stops sending
            await set(ref(db, 'active_session'), null);
            await signOut(auth);
            navigate('/login');
        } catch (error) {
            console.error("Logout Error:", error);
            alert("Failed to log out.");
        }
    };

    // --- ACTIVE SESSION: Tell hardware & capture script which patient is live ---
    useEffect(() => {
        if (!patientId) return;
        // Write active patient to Firebase so:
        //   1. Hardware reads it and pushes to THIS patient only
        //   2. capture_vitals.py saves to the correct local file
        set(ref(db, 'active_session'), {
            patientId: patientId,
            openedAt: Date.now()
        });
        // Clean up: clear session when dashboard unmounts (user navigates away)
        return () => {
            set(ref(db, 'active_session'), null);
        };
    }, [patientId]);

    useEffect(() => {
        if (!patientId) {
            setLoading(false);
            return;
        }

        const patientRef = ref(db, `patients/${patientId}`);
        const unsubscribe = onValue(patientRef, (snapshot) => {
            const data = snapshot.val();
            if (data) {
                setPatient(data);

                const newVitals = data.vitals as VitalsData;
                const isLiveAnomaly = newVitals.status === 'Anomaly';
                const newTimestamp = newVitals.timestamp;

                if (isLiveAnomaly) {
                    setIsAlertVisible(true);

                    if (alertTimeoutRef.current) {
                        clearTimeout(alertTimeoutRef.current);
                        alertTimeoutRef.current = null;
                    }

                    const now = Date.now();
                    const timeSinceLastCall = now - lastGeminiCallTimestampRef.current;

                    if (newTimestamp !== lastAnomalyTimestampRef.current && timeSinceLastCall > GEMINI_THROTTLE_MS) {
                        setAnalysisState("loading");
                        lastAnomalyTimestampRef.current = newTimestamp;
                        lastGeminiCallTimestampRef.current = now;

                        getGeminiAnalysis(newVitals)
                            .then((result) => {
                                setAnalysis(result);
                                setAnalysisState("success");
                            })
                            .catch((err) => {
                                console.error("Gemini call failed:", err);
                                setAnalysis("Error: Could not get AI analysis.");
                                setAnalysisState("error");
                            });
                    }
                } else {
                    if (isAlertVisible && !alertTimeoutRef.current) {
                        alertTimeoutRef.current = setTimeout(() => {
                            setIsAlertVisible(false);
                            setAnalysisState("idle");
                            setAnalysis("");
                            lastAnomalyTimestampRef.current = null;
                            alertTimeoutRef.current = null;
                        }, ALERT_COOLDOWN_MS);
                    }
                }
            } else {
                setPatient(null);
            }
            setLoading(false);
        }, (error) => {
            console.error("Firebase Read Error:", error);
            setLoading(false);
        });

        return () => {
            unsubscribe();
            if (alertTimeoutRef.current) clearTimeout(alertTimeoutRef.current);
        };
    }, [patientId, isAlertVisible]);

    if (loading) return (
        <div className="loading-screen">
            <div className="spinner"></div>
            <p>Syncing Patient Data...</p>
        </div>
    );

    if (!patient) return (
        <div className="error-screen">
            <h2>No Data Found</h2>
            <p>Could not locate records for ID: {patientId}</p>
            <button onClick={handleLogout} className="btn-secondary">Log Out</button>
        </div>
    );

    return (
        <div className="app-container">
            {/* --- Navigation Bar --- */}
            <nav className="top-nav">
                <div className="nav-brand">
                    <div className="logo-icon"></div>
                    <h1>MediSense <span className="brand-highlight">AI</span></h1>
                </div>
                <div className="nav-actions">
                    <div className="user-info">
                        <span className="user-role">{role === 'admin' ? 'Administrator' : 'Patient View'}</span>
                        <span className="user-email">{currentUser?.email}</span>
                    </div>
                    <button onClick={handleLogout} className="btn-logout">
                        Log Out
                    </button>
                </div>
            </nav>

            <main className="dashboard-content">
                {/* --- Header Section --- */}
                <header className="dashboard-header">
                    <div className="patient-intro">
                        <h2>{patient.profile.name}</h2>
                        <div className="patient-meta">
                            <span className="badge condition">{patient.profile.condition}</span>
                            <span className="badge age">{patient.profile.age} Years Old</span>
                        </div>
                    </div>
                    <div className="last-sync">
                        <span className="sync-label">Last Vitals Update</span>
                        <span className="sync-time">
                            {patient.vitals.timestamp
                                ? format(new Date(patient.vitals.timestamp), 'h:mm:ss a')
                                : 'Waiting...'}
                        </span>
                    </div>
                </header>

                {/* --- Alerts & Analysis --- */}
                {isAlertVisible && (
                    <section className="alert-section">
                        <div className="critical-alert-card">
                            <div className="alert-icon">⚠️</div>
                            <div className="alert-content">
                                <h3>Critical Anomaly Detected</h3>
                                <p>{patient.vitals.anomalyReason || "Irregular vitals patterns detected by AI Sentry."}</p>
                            </div>
                        </div>

                        {analysisState !== "idle" && (
                            <div className={`ai-analysis-card ${analysisState}`}>
                                <div className="ai-header">
                                    <span className="ai-avatar">🤖</span>
                                    <h3>Gemini AI Analysis</h3>
                                </div>
                                {analysisState === "loading" && <p className="pulsing">Analyzing vitals patterns...</p>}
                                {analysisState === "error" && <p className="error-text">Analysis unavailable.</p>}
                                {analysisState === "success" && <div className="ai-markdown">{analysis}</div>}
                            </div>
                        )}
                    </section>
                )}

                {/* --- Vitals Grid --- */}
                <section className="vitals-grid">
                    <div className="vital-card heart-rate">
                        <div className="card-header">
                            <span className="icon">♥</span>
                            <h4>Heart Rate</h4>
                        </div>
                        <div className="card-body">
                            <span className="value">{patient.vitals.heartRate.toFixed(0)}</span>
                            <span className="unit">bpm</span>
                        </div>
                    </div>

                    <div className="vital-card spo2">
                        <div className="card-header">
                            <span className="icon">💧</span>
                            <h4>SpO2</h4>
                        </div>
                        <div className="card-body">
                            <span className="value">{patient.vitals.spo2}</span>
                            <span className="unit">%</span>
                        </div>
                    </div>

                    <div className="vital-card temp">
                        <div className="card-header">
                            <span className="icon">🌡</span>
                            <h4>Temperature</h4>
                        </div>
                        <div className="card-body">
                            <span className="value">{patient.vitals.temperature.toFixed(1)}</span>
                            <span className="unit">°C</span>
                        </div>
                    </div>

                    <div className="vital-card weight">
                        <div className="card-header">
                            <span className="icon">⚖</span>
                            <h4>IV Fluid Level</h4>
                        </div>
                        <div className="card-body">
                            <span className="value">{patient.vitals.weight.toFixed(0)}</span>
                            <span className="unit">g</span>
                        </div>
                    </div>

                    <div className="vital-card activity">
                        <div className="card-header">
                            <span className="icon">🏃</span>
                            <h4>Motion Activity</h4>
                        </div>
                        <div className="card-body">
                            <span className="value">{patient.vitals.activity.toFixed(2)}</span>
                            <span className="unit">idx</span>
                        </div>
                    </div>

                    <div className={`vital-card status ${patient.vitals.status}`}>
                        <div className="card-header">
                            <span className="icon">⚕</span>
                            <h4>Overall Status</h4>
                        </div>
                        <div className="card-body">
                            <span className="status-badge">{patient.vitals.status}</span>
                        </div>
                    </div>
                </section>

                {/* --- Charts --- */}
                <section className="charts-section">
                    <h3>Live Vitals History</h3>
                    <div className="chart-container">
                        <VitalsChart patientId={patientId} liveVitals={patient.vitals} />
                    </div>
                </section>
            </main>
        </div>
    );
};

export default PatientDashboard;
