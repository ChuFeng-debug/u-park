import { useEffect, useRef } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../../contexts/AuthContext";

/**
 * Onglets de gestion. Chacun est réservé à un rôle : l'administrateur gère
 * les comptes, le gestionnaire gère les zones. Un compte qui cumule les deux
 * rôles voit tous les onglets.
 */
export const TABS = [
  { to: "/admin", label: "Tableau de bord", end: true, role: "administrateur" },
  { to: "/admin/utilisateurs", label: "Utilisateurs", role: "administrateur" },
  { to: "/admin/pmr", label: "Accès PMR", role: "administrateur" },
  { to: "/admin/journal", label: "Journal", role: "administrateur" },
  { to: "/admin/zones", label: "Zones et blocages", role: "gestionnaire" },
  { to: "/admin/regles", label: "Règles d'accès", role: "gestionnaire" },
  { to: "/admin/demandes", label: "Demandes visiteurs", role: "gestionnaire" },
  { to: "/admin/incidents", label: "Incidents", role: "gestionnaire" },
  { to: "/admin/reservations", label: "Réservations", role: "gestionnaire" },
];

export default function AdminLayout() {
  const { user } = useAuth();
  const roles = user?.roles ?? [];
  const tabs = TABS.filter((tab) => roles.includes(tab.role));
  const tabsRef = useRef<HTMLElement>(null);
  const { pathname } = useLocation();

  // Sur téléphone, la barre d'onglets défile : on amène l'onglet de la page
  // ouverte dans la zone visible, sinon il peut rester caché hors de l'écran.
  useEffect(() => {
    tabsRef.current
      ?.querySelector("a.active")
      ?.scrollIntoView?.({ block: "nearest", inline: "nearest" });
  }, [pathname]);

  return (
    <div className="admin">
      <nav className="admin__tabs" aria-label="Gestion" ref={tabsRef}>
        {tabs.map((tab) => (
          <NavLink key={tab.to} to={tab.to} end={tab.end}>
            {tab.label}
          </NavLink>
        ))}
      </nav>
      <Outlet />
    </div>
  );
}
