import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import AdminLayout from "./AdminLayout";

// Le compte connecté est choisi par chaque test, sans appeler l'API.
const auth = vi.hoisted(() => ({ user: null as { roles: string[] } | null }));
vi.mock("../../contexts/AuthContext", () => ({ useAuth: () => auth }));

function afficher(roles: string[]) {
  auth.user = { roles };
  render(
    <MemoryRouter initialEntries={["/admin"]}>
      <AdminLayout />
    </MemoryRouter>,
  );
}

const ONGLETS_COMPTES = ["Tableau de bord", "Utilisateurs", "Accès PMR", "Journal"];
const ONGLETS_ZONES = ["Zones et blocages", "Règles d'accès", "Demandes visiteurs", "Incidents", "Réservations"];

beforeEach(() => {
  auth.user = null;
});

describe("onglets de gestion selon le rôle", () => {
  it("l'administrateur ne voit que les comptes", () => {
    afficher(["administrateur"]);
    ONGLETS_COMPTES.forEach((t) => expect(screen.getByRole("link", { name: t })).toBeInTheDocument());
    ONGLETS_ZONES.forEach((t) => expect(screen.queryByRole("link", { name: t })).not.toBeInTheDocument());
  });

  it("le gestionnaire ne voit que les zones", () => {
    afficher(["gestionnaire"]);
    ONGLETS_ZONES.forEach((t) => expect(screen.getByRole("link", { name: t })).toBeInTheDocument());
    ONGLETS_COMPTES.forEach((t) => expect(screen.queryByRole("link", { name: t })).not.toBeInTheDocument());
  });

  it("un compte qui cumule les deux rôles voit tout", () => {
    afficher(["administrateur", "gestionnaire"]);
    [...ONGLETS_COMPTES, ...ONGLETS_ZONES].forEach((t) =>
      expect(screen.getByRole("link", { name: t })).toBeInTheDocument(),
    );
  });
});
