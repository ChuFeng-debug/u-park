import { describe, expect, it } from "vitest";
import { formatPercent, formatRange, toDateInput, toDatetimeLocal } from "./format";

describe("formatPercent", () => {
  it("affiche un taux avec une décimale à la française", () => {
    expect(formatPercent(0.276)).toBe("27,6 %");
  });

  it("n'affiche pas de décimale inutile", () => {
    expect(formatPercent(1)).toBe("100 %");
    expect(formatPercent(0)).toBe("0 %");
  });
});

describe("dates des formulaires", () => {
  it("toDateInput complète le mois et le jour avec un zéro", () => {
    expect(toDateInput(new Date(2026, 0, 5))).toBe("2026-01-05");
  });

  it("toDatetimeLocal donne le format d'un champ datetime-local", () => {
    expect(toDatetimeLocal(new Date(2026, 10, 25, 8, 5))).toBe("2026-11-25T08:05");
  });
});

describe("formatRange", () => {
  it("n'écrit la date qu'une fois pour un créneau sur une seule journée", () => {
    const debut = new Date(2026, 10, 25, 8, 0).toISOString();
    const fin = new Date(2026, 10, 25, 10, 0).toISOString();
    expect(formatRange(debut, fin)).toBe("25/11/2026 · 08:00 – 10:00");
  });
});
