import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import { AuthProvider, useAuth } from "./context/AuthContext";
import AgentProgressPage from "./pages/AgentProgressPage";
import AuthPage from "./pages/AuthPage";
import CataloguePage from "./pages/CataloguePage";
import EvaluationResultsPage from "./pages/EvaluationResultsPage";
import LandingPage from "./pages/LandingPage";
import MentorDashboard from "./pages/MentorDashboard";
import RevisedProposalPage from "./pages/RevisedProposalPage";
import StudentDashboard from "./pages/StudentDashboard";
import SubmitProposalPage from "./pages/SubmitProposalPage";

function ProtectedRoute({ children, role }) {
  const { user, loading } = useAuth();
  if (loading) {
    return <div className="p-10 text-center text-sm text-slate-500">Loading session...</div>;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (role && user.role !== role) {
    return <Navigate to={user.role === "mentor" ? "/mentor" : "/dashboard"} replace />;
  }
  return children;
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="min-h-screen flex flex-col bg-slate-50">
          <Navbar />
          <main className="flex-1">
            <Routes>
              <Route path="/" element={<LandingPage />} />
              <Route path="/login" element={<AuthPage defaultMode="login" />} />
              <Route path="/register" element={<AuthPage defaultMode="register" />} />
              <Route path="/catalogue" element={<CataloguePage />} />

              <Route
                path="/dashboard"
                element={
                  <ProtectedRoute role="student">
                    <StudentDashboard />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/submit"
                element={
                  <ProtectedRoute role="student">
                    <SubmitProposalPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/proposals/:id/progress"
                element={
                  <ProtectedRoute>
                    <AgentProgressPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/proposals/:id"
                element={
                  <ProtectedRoute>
                    <EvaluationResultsPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/proposals/:id/revised"
                element={
                  <ProtectedRoute>
                    <RevisedProposalPage />
                  </ProtectedRoute>
                }
              />
              <Route
                path="/mentor"
                element={
                  <ProtectedRoute role="mentor">
                    <MentorDashboard />
                  </ProtectedRoute>
                }
              />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Routes>
          </main>
        </div>
      </BrowserRouter>
    </AuthProvider>
  );
}
