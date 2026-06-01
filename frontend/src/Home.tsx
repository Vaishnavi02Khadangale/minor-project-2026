import React from 'react';
import { Link } from 'react-router-dom';
import './Home.css';

const Home = () => {
    return (
        <div className="home-container">
            {/* Header / Nav */}
            <header className="home-nav">
                <div className="logo">Digital Nurse</div>
                <div className="nav-links">
                    <Link to="/login" className="btn-link">Login</Link>
                    <Link to="/signup" className="btn-link fill">Sign Up</Link>
                </div>
            </header>

            {/* Hero Section */}
            <section className="hero-section">
                <div className="hero-content">
                    <h1>The Future of Patient Monitoring</h1>
                    <p>AI-driven insights for real-time healthcare. Sentry AI monitors vitals 24/7 so you can focus on care.</p>

                    <div className="feature-grid-hero">
                        <div className="feature-card-mini">
                            <div className="icon">📊</div>
                            <h3>Real-Time Vitals</h3>
                            <p>Track Heart Rate, SpO2, and Temp instantly.</p>
                        </div>
                        <div className="feature-card-mini">
                            <div className="icon">🤖</div>
                            <h3>Gemini AI</h3>
                            <p>Smart analysis to detect anomalies.</p>
                        </div>
                        <div className="feature-card-mini">
                            <div className="icon">🚨</div>
                            <h3>Instant Alerts</h3>
                            <p>Immediate notifications for critical drifts.</p>
                        </div>
                    </div>
                </div>

                <div className="hero-graphic-container">
                    <div className="mockup-window">
                        <div className="mockup-header">
                            <span className="dot"></span>
                            <span className="dot"></span>
                            <span className="dot"></span>
                        </div>
                        <div className="mockup-body">
                            <div className="skeleton-header"></div>
                            <div className="skeleton-grid">
                                <div className="skeleton-card"></div>
                                <div className="skeleton-card"></div>
                                <div className="skeleton-card"></div>
                            </div>
                            <div className="skeleton-chart"></div>
                        </div>
                    </div>
                    <div className="floating-badge">
                        <span>❤️</span> 98 bpm
                    </div>
                </div>
            </section>

            <footer className="home-footer">
                <p>&copy; 2025 Digital Nurse Project. Empowering Care.</p>
            </footer>
        </div>
    );
};

export default Home;
