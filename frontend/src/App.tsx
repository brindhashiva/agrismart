import { Route, Routes } from "react-router-dom";

import { Layout } from "./components/layout/Layout";
import { ProtectedRoute } from "./components/auth/ProtectedRoute";
import { AlertsPage } from "./pages/AlertsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { FarmDetailPage } from "./pages/FarmDetailPage";
import { FarmsPage } from "./pages/FarmsPage";
import { FeaturePage } from "./pages/FeaturePage";
import { IotMonitoringPage } from "./pages/IotMonitoringPage";
import { LoginPage } from "./pages/LoginPage";
import { NotFoundPage } from "./pages/NotFoundPage";
import { RegisterPage } from "./pages/RegisterPage";

export function App() {
  return (
    <Routes>
      {/* Public auth routes share the layout shell */}
      <Route element={<Layout />}>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/register" element={<RegisterPage />} />

        {/* Protected routes — redirect to /login when no session */}
        <Route element={<ProtectedRoute />}>
          <Route index element={<DashboardPage />} />
          <Route path="/farms" element={<FarmsPage />} />
          <Route path="/farms/:farmId" element={<FarmDetailPage />} />
          <Route
            path="/modules/iot-monitoring"
            element={<IotMonitoringPage />}
          />
          <Route path="/modules/anomaly-detection" element={<AlertsPage />} />
          {/* All other planned feature modules render the Coming Soon stub */}
          <Route path="/modules/:featureId" element={<FeaturePage />} />
        </Route>

        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
