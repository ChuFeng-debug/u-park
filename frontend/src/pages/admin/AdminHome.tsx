import { Navigate } from "react-router-dom";
import { useAuth } from "../../contexts/AuthContext";
import DashboardPage from "./DashboardPage";

/**
 * Accueil de /admin selon le rôle : l'administrateur des comptes arrive sur le
 * tableau de bord, le gestionnaire des zones sur la gestion des zones.
 */
export default function AdminHome() {
  const { user } = useAuth();
  if (user?.roles.includes("administrateur")) return <DashboardPage />;
  return <Navigate to="/admin/zones" replace />;
}
