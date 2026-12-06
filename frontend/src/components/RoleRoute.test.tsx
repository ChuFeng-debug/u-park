import { render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import type { UserOut } from "../types/api";
import ProtectedRoute from "./ProtectedRoute";
import RoleRoute from "./RoleRoute";

// On remplace le contexte d'authentification : chaque test choisit
// l'utilisateur connecté, sans appeler l'API.
const auth = vi.hoisted(() => ({ user: null as unknown, loading: false }));
vi.mock("../contexts/AuthContext", () => ({ useAuth: () => auth }));

function utilisateur(roles: string[]): UserOut {
  return {
    id_utilisateur: 1,
    email: "test@campus.fr",
    nom_utilisateur: "Test",
    prenom_utilisateur: "Alice",
    statut_compte: "actif",
    besoin_pmr: false,
    roles,
  };
}

function afficher(url: string) {
  render(
    <MemoryRouter initialEntries={[url]}>
      <Routes>
        <Route path="/login" element={<p>Page de connexion</p>} />
        <Route element={<ProtectedRoute />}>
          <Route path="/reservations" element={<p>Mes réservations</p>} />
        </Route>
        <Route element={<RoleRoute roles={["administrateur"]} />}>
          <Route path="/admin" element={<p>Tableau de bord</p>} />
        </Route>
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  auth.user = null;
  auth.loading = false;
});

describe("RoleRoute (pages réservées à un rôle)", () => {
  it("refuse l'administration à un étudiant (critère 4)", () => {
    auth.user = utilisateur(["etudiant"]);
    afficher("/admin");
    expect(screen.getByText("Accès refusé")).toBeInTheDocument();
    expect(screen.queryByText("Tableau de bord")).not.toBeInTheDocument();
  });

  it("ouvre l'administration à un administrateur", () => {
    auth.user = utilisateur(["administrateur"]);
    afficher("/admin");
    expect(screen.getByText("Tableau de bord")).toBeInTheDocument();
  });

  it("envoie vers la connexion si personne n'est connecté", () => {
    afficher("/admin");
    expect(screen.getByText("Page de connexion")).toBeInTheDocument();
  });

  it("attend la fin du chargement du compte avant de décider", () => {
    auth.loading = true;
    afficher("/admin");
    expect(screen.getByText("Chargement…")).toBeInTheDocument();
  });
});

describe("ProtectedRoute (pages réservées aux comptes connectés)", () => {
  it("envoie vers la connexion si personne n'est connecté", () => {
    afficher("/reservations");
    expect(screen.getByText("Page de connexion")).toBeInTheDocument();
  });

  it("affiche la page pour un utilisateur connecté", () => {
    auth.user = utilisateur(["etudiant"]);
    afficher("/reservations");
    expect(screen.getByText("Mes réservations")).toBeInTheDocument();
  });
});
