import { useEffect, useRef } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";

const TABS = [
  { to: "/admin", label: "Tableau de bord", end: true },
  { to: "/admin/zones", label: "Zones et blocages" },
  { to: "/admin/regles", label: "Règles d'accès" },
  { to: "/admin/demandes", label: "Demandes visiteurs" },
  { to: "/admin/incidents", label: "Incidents" },
  { to: "/admin/reservations", label: "Réservations" },
  { to: "/admin/utilisateurs", label: "Utilisateurs" },
  { to: "/admin/journal", label: "Journal" },
];

export default function AdminLayout() {
  const tabsRef = useRef<HTMLElement>(null);
  const { pathname } = useLocation();

  // Sur téléphone, la barre d'onglets défile : on amène l'onglet de la page
  // ouverte dans la zone visible, sinon il peut rester caché hors de l'écran.
  useEffect(() => {
    tabsRef.current
      ?.querySelector("a.active")
      ?.scrollIntoView({ block: "nearest", inline: "nearest" });
  }, [pathname]);

  return (
    <div className="admin">
      <nav className="admin__tabs" aria-label="Administration" ref={tabsRef}>
        {TABS.map((tab) => (
          <NavLink key={tab.to} to={tab.to} end={tab.end}>
            {tab.label}
          </NavLink>
        ))}
      </nav>
      <Outlet />
    </div>
  );
}
