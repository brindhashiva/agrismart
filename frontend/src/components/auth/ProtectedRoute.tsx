import { Navigate, Outlet } from "react-router-dom";

import { useAuth } from "../../contexts/AuthContext";
import { LoadingState } from "../common/LoadingState";

export function ProtectedRoute() {
  const { user, booting } = useAuth();
  if (booting) {
    return <LoadingState label="Loading session…" />;
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  return <Outlet />;
}
