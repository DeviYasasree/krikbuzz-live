import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AuthProvider } from './context/AuthContext';
import { Navbar } from './components/Navbar';
import { LandingPage } from './pages/LandingPage';
import { AuthPage } from './pages/AuthPage';
import { MatchCentrePage } from './pages/MatchCentrePage';
import { ProfilePage } from './pages/ProfilePage';

export const App: React.FC = () => {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="relative min-h-screen text-slate-100">
          {/* Global Full-Viewport Cricket Stadium Background */}
          <div
            aria-hidden="true"
            className="pointer-events-none fixed inset-0 -z-10 overflow-hidden"
          >
            <img
              src="/images/stadium-night-bg.jpg"
              alt=""
              className="h-full w-full object-cover object-center scale-[1.01]"
            />
            {/* Balanced dark black & forest-green overlay preserving floodlights & lush pitch */}
            <div className="absolute inset-0 bg-gradient-to-b from-[#04080a]/72 via-[#06110c]/58 to-[#040907]/82" />
            <div className="absolute inset-0 bg-[radial-gradient(ellipse_90%_55%_at_50%_62%,rgba(16,185,129,0.06),transparent_70%)]" />
          </div>

          <div className="relative z-0 flex min-h-screen flex-col">
            <Navbar />
            <div className="flex-1">
              <Routes>
                <Route path="/" element={<LandingPage />} />
                <Route path="/login" element={<AuthPage mode="login" />} />
                <Route path="/signup" element={<AuthPage mode="signup" />} />
                <Route path="/match/:matchId" element={<MatchCentrePage />} />
                <Route path="/profile" element={<ProfilePage />} />
                <Route path="*" element={<Navigate to="/" replace />} />
              </Routes>
            </div>
          </div>
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
};

export default App;
