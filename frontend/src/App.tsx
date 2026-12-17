import { Route, Routes } from "react-router-dom";

import { Layout } from "./components/layout/Layout";
import { DashboardPage } from "./pages/DashboardPage";
import { FeaturePage } from "./pages/FeaturePage";
import { NotFoundPage } from "./pages/NotFoundPage";

export function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<DashboardPage />} />
        <Route path="/modules/:featureId" element={<FeaturePage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  );
}
