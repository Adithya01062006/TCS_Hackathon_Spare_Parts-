import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./components/AuthContext";
import { ToastProvider } from "./components/ToastContext";

import LoginPage from "./pages/LoginPage";
import DashboardPage from "./pages/DashboardPage";
import InventoryPage from "./pages/InventoryPage";
import DemandPredictionPage from "./pages/DemandPredictionPage";
import MachinesPage from "./pages/MachinesPage";
import MaintenancePage from "./pages/MaintenancePage";
import PurchaseRequestsPage from "./pages/PurchaseRequestsPage";
import UsersPage from "./pages/UsersPage";

function RoleRoute({ allowedRoles, children }) {
  const { user, loading } = useAuth();
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-100 text-navy-900 font-semibold">
        Loading Spare Parts AI Planner...
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/dashboard" replace />;
  }
  return children;
}

function PublicOnlyRoute({ children }) {
  const { user, loading } = useAuth();
  if (loading) return null;
  if (user) return <Navigate to="/dashboard" replace />;
  return children;
}

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route
              path="/login"
              element={
                <PublicOnlyRoute>
                  <LoginPage />
                </PublicOnlyRoute>
              }
            />
            <Route
              path="/dashboard"
              element={
                <RoleRoute allowedRoles={["admin", "engineer", "inventory_manager"]}>
                  <DashboardPage />
                </RoleRoute>
              }
            />
            <Route
              path="/users"
              element={
                <RoleRoute allowedRoles={["admin"]}>
                  <UsersPage />
                </RoleRoute>
              }
            />
            <Route
              path="/inventory"
              element={
                <RoleRoute allowedRoles={["admin", "inventory_manager"]}>
                  <InventoryPage />
                </RoleRoute>
              }
            />
            <Route
              path="/purchase-requests"
              element={
                <RoleRoute allowedRoles={["admin", "inventory_manager"]}>
                  <PurchaseRequestsPage />
                </RoleRoute>
              }
            />
            <Route
              path="/machines"
              element={
                <RoleRoute allowedRoles={["admin", "engineer"]}>
                  <MachinesPage />
                </RoleRoute>
              }
            />
            <Route
              path="/maintenance"
              element={
                <RoleRoute allowedRoles={["admin", "engineer"]}>
                  <MaintenancePage />
                </RoleRoute>
              }
            />
            <Route
              path="/demand-prediction"
              element={
                <RoleRoute allowedRoles={["admin", "engineer"]}>
                  <DemandPredictionPage />
                </RoleRoute>
              }
            />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  );
}
