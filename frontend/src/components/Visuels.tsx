import type { CSSProperties } from "react";

/**
 * Anneau de remplissage d'une zone : la part de places libres sur le créneau.
 *
 * Purement décoratif (aria-hidden) : l'information exacte reste écrite à côté
 * (« 13 / 55 libres »), lisible par un lecteur d'écran.
 */
export function OccupancyRing({ libres, total }: { libres: number; total: number }) {
  const ratio = total > 0 ? libres / total : 0;
  const rayon = 22;
  const circonference = 2 * Math.PI * rayon;
  const ton = ratio === 0 ? "full" : ratio <= 0.25 ? "tight" : "ok";
  const style = {
    "--c": circonference,
    "--v": circonference * (1 - ratio),
  } as CSSProperties;
  return (
    <svg className={`ring ring--${ton}`} width="56" height="56" viewBox="0 0 56 56" aria-hidden="true">
      <circle className="ring__track" cx="28" cy="28" r={rayon} />
      <circle
        className="ring__value"
        cx="28"
        cy="28"
        r={rayon}
        style={style}
        transform="rotate(-90 28 28)"
      />
      <text className="ring__label" x="28" y="32" textAnchor="middle">
        {Math.round(ratio * 100)}%
      </text>
    </svg>
  );
}

/** Petite voiture, dessinée sur les places déjà prises. Décorative. */
export function CarIcon() {
  return (
    <svg className="car-icon" width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
      <path
        fill="currentColor"
        d="M5 11l1.5-4.5A2 2 0 0 1 8.4 5h7.2a2 2 0 0 1 1.9 1.5L19 11h.5A1.5 1.5 0 0 1 21 12.5V16a1 1 0 0 1-1 1h-1a2 2 0 0 1-4 0H9a2 2 0 0 1-4 0H4a1 1 0 0 1-1-1v-3.5A1.5 1.5 0 0 1 4.5 11H5zm2.1 0h9.8l-1.2-3.6a.5.5 0 0 0-.5-.4H8.8a.5.5 0 0 0-.5.4L7.1 11z"
      />
    </svg>
  );
}

/** Points lumineux qui flottent dans la bannière : position x %, y %, taille px. */
const POINTS: Array<[number, number, number]> = [
  [6, 18, 10], [14, 72, 6], [22, 34, 14], [31, 84, 8], [39, 12, 6], [47, 58, 12], [55, 26, 8],
  [62, 78, 16], [69, 40, 6], [76, 14, 10], [83, 64, 8], [90, 30, 12], [95, 82, 6], [3, 90, 8],
];

export function FloatingDots() {
  return (
    <div className="floating-dots" aria-hidden="true">
      {POINTS.map(([x, y, taille], i) => (
        <span
          key={i}
          style={{
            left: `${x}%`,
            top: `${y}%`,
            width: taille,
            height: taille,
            animationDelay: `${(i % 7) * -1.3}s`,
            animationDuration: `${7 + (i % 5)}s`,
          }}
        />
      ))}
    </div>
  );
}
