import { useCallback, useEffect, useState } from "react";
import type { FormEvent } from "react";
import { fetchJustificatifPmr, listPmr, refuserPmr, validerPmr } from "../../api/admin";
import { extractErrorMessage } from "../../api/http";
import { ErrorMessage, Loading, SuccessMessage } from "../../components/Feedback";
import { useApi } from "../../hooks/useApi";
import type { PmrDemandeOut } from "../../types/api";
import { formatDateTime, toDateInput } from "../../utils/format";

const STATUT_LABEL: Record<string, string> = {
  en_attente: "en attente",
  verifie: "vérifiée",
  refuse: "refusée",
};

// Les chips de statut réutilisent les couleurs des demandes visiteurs.
const STATUT_CHIP: Record<string, string> = {
  en_attente: "en_attente",
  verifie: "validee",
  refuse: "refusee",
};

function formatJour(iso: string | null): string {
  return iso ? new Date(`${iso}T00:00`).toLocaleDateString("fr-FR") : "—";
}

/**
 * Photo de la carte, chargée avec le jeton de l'administrateur puis affichée
 * localement. Elle n'est jamais mise en cache ni téléchargée sur le disque.
 */
function Justificatif({ idUtilisateur }: { idUtilisateur: number }) {
  const [url, setUrl] = useState<string | null>(null);
  const [type, setType] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let objectUrl: string | null = null;
    fetchJustificatifPmr(idUtilisateur)
      .then((blob) => {
        objectUrl = URL.createObjectURL(blob);
        setType(blob.type);
        setUrl(objectUrl);
      })
      .catch((err) => setError(extractErrorMessage(err, "Impossible d'afficher la carte")));
    // La copie locale est libérée dès que la carte n'est plus affichée.
    return () => {
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [idUtilisateur]);

  if (error) return <p className="form-error">{error}</p>;
  if (!url) return <Loading />;
  if (type === "application/pdf") {
    return (
      <a href={url} target="_blank" rel="noreferrer">
        Ouvrir la carte (PDF)
      </a>
    );
  }
  return <img className="pmr-card-photo" src={url} alt="Carte mobilité inclusion déposée" />;
}

function DemandeCard({ demande, onDone }: { demande: PmrDemandeOut; onDone: (message: string) => void }) {
  const [voir, setVoir] = useState(false);
  const [mode, setMode] = useState<"idle" | "refuser">("idle");
  const [dateFin, setDateFin] = useState(demande.date_fin_declaree_pmr ?? "");
  const [motif, setMotif] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const demain = new Date();
  demain.setDate(demain.getDate() + 1);
  const nom = `${demande.prenom_utilisateur} ${demande.nom_utilisateur}`;

  async function run(action: () => Promise<unknown>, message: string) {
    setError(null);
    setSubmitting(true);
    try {
      await action();
      onDone(message);
    } catch (err) {
      setError(extractErrorMessage(err, "Action impossible"));
    } finally {
      setSubmitting(false);
    }
  }

  function handleValider(e: FormEvent) {
    e.preventDefault();
    void run(() => validerPmr(demande.id_utilisateur, dateFin), `Accès PMR accordé à ${nom}.`);
  }

  function handleRefuser(e: FormEvent) {
    e.preventDefault();
    void run(() => refuserPmr(demande.id_utilisateur, motif), `Demande de ${nom} refusée.`);
  }

  const enAttente = demande.statut_pmr === "en_attente";

  return (
    <li className="card">
      <div className="card__header">
        <strong>{nom}</strong>
        <span className={`status-chip status-chip--${STATUT_CHIP[demande.statut_pmr]}`}>
          {STATUT_LABEL[demande.statut_pmr] ?? demande.statut_pmr}
        </span>
      </div>
      {demande.date_demande_pmr && (
        <p className="muted">Demande du {formatDateTime(demande.date_demande_pmr)}</p>
      )}
      {enAttente ? (
        <p className="muted">Fin de validité annoncée : {formatJour(demande.date_fin_declaree_pmr)}</p>
      ) : (
        <p className="muted">
          {demande.statut_pmr === "verifie"
            ? `Carte valable jusqu'au ${formatJour(demande.date_fin_validite_pmr)}`
            : `Motif : ${demande.motif_refus_pmr ?? "—"}`}
          {demande.date_verification_pmr && ` · décidé le ${formatDateTime(demande.date_verification_pmr)}`}
        </p>
      )}

      {enAttente && demande.a_justificatif && (
        <>
          {voir ? (
            <Justificatif idUtilisateur={demande.id_utilisateur} />
          ) : (
            <button type="button" className="button--secondary" onClick={() => setVoir(true)}>
              Voir la carte
            </button>
          )}
        </>
      )}

      {enAttente && mode === "idle" && (
        <form className="inline-form" onSubmit={handleValider}>
          <label>
            Valable jusqu'au
            <input
              type="date"
              required
              min={toDateInput(demain)}
              value={dateFin}
              onChange={(e) => setDateFin(e.target.value)}
            />
          </label>
          <button type="submit" disabled={submitting}>
            Valider
          </button>
          <button type="button" className="link-button link-button--danger" onClick={() => setMode("refuser")}>
            Refuser
          </button>
        </form>
      )}
      {enAttente && mode === "refuser" && (
        <form className="inline-form" onSubmit={handleRefuser}>
          <label>
            Motif du refus (visible par la personne)
            <input required minLength={3} maxLength={255} value={motif} onChange={(e) => setMotif(e.target.value)} />
          </label>
          <button type="submit" className="button--danger" disabled={submitting}>
            Refuser
          </button>
          <button type="button" className="link-button" onClick={() => setMode("idle")}>
            Annuler
          </button>
        </form>
      )}
      <ErrorMessage message={error} />
    </li>
  );
}

export default function PmrPage() {
  const [statut, setStatut] = useState("en_attente");
  const [message, setMessage] = useState<string | null>(null);
  const loader = useCallback(() => listPmr(statut), [statut]);
  const demandes = useApi(loader, "Impossible de charger les demandes PMR");

  return (
    <div>
      <h1>Accès PMR</h1>
      <p className="muted">
        Vérifiez la carte mobilité inclusion (mention « stationnement ») et sa date de fin de validité. La
        photo est supprimée dès votre décision, et chaque consultation est inscrite au journal.
      </p>
      <div className="filters">
        <label>
          Statut
          <select value={statut} onChange={(e) => setStatut(e.target.value)}>
            <option value="en_attente">En attente</option>
            <option value="verifie">Vérifiées</option>
            <option value="refuse">Refusées</option>
          </select>
        </label>
      </div>
      <SuccessMessage message={message} />
      <ErrorMessage message={demandes.error} onRetry={demandes.reload} />
      {demandes.loading && !demandes.data && <Loading />}
      {demandes.data && demandes.data.length === 0 && <p className="muted">Aucune demande.</p>}
      <ul className="card-list">
        {demandes.data?.map((demande) => (
          <DemandeCard
            key={`${demande.id_utilisateur}-${demande.statut_pmr}`}
            demande={demande}
            onDone={(msg) => {
              setMessage(msg);
              void demandes.reload();
            }}
          />
        ))}
      </ul>
    </div>
  );
}
