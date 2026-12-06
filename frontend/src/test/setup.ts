// Ajoute les vérifications sur le DOM (toBeInTheDocument, etc.) à expect.
import "@testing-library/jest-dom/vitest";
import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

// Démonte les composants rendus entre deux tests.
afterEach(() => cleanup());
