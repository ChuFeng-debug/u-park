"""Vérification de la carte mobilité inclusion (CMI) pour l'accès aux places PMR.

Parcours :
1. L'usager dépose une photo de sa carte et sa date de fin de validité, avec
   son accord explicite. Sa demande passe « en attente ».
2. Un administrateur des comptes consulte la photo, puis valide (avec la date
   de fin de validité) ou refuse (avec un motif).
3. Dans les deux cas, la photo est supprimée : on ne garde que le résultat
   (statut, date de vérification, vérificateur, fin de validité).

La carte révèle un handicap : c'est une donnée de santé, donc une donnée
sensible au sens du RGPD. D'où la minimisation : la photo n'existe que le
temps de la vérification, n'est jamais servie publiquement, et chaque
consultation est journalisée.
"""

import uuid
from datetime import UTC, date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Utilisateur
from app.services.exceptions import ConflictError, InvalidRequestError, NotFoundError

TAILLE_MAX = 5 * 1024 * 1024  # 5 Mo

# Formats acceptés, reconnus à leur signature et non à l'extension annoncée.
SIGNATURES: dict[str, tuple[bytes, str]] = {
    "jpg": (b"\xff\xd8\xff", "image/jpeg"),
    "png": (b"\x89PNG\r\n\x1a\n", "image/png"),
    "pdf": (b"%PDF", "application/pdf"),
}


def _now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def aujourd_hui() -> date:
    """Date du jour au campus (les validités de carte se comptent en jours)."""
    return datetime.now(ZoneInfo(settings.campus_timezone)).date()


def _dossier() -> Path:
    dossier = Path(settings.upload_dir) / "pmr"
    dossier.mkdir(parents=True, exist_ok=True)
    return dossier


def _format(contenu: bytes) -> str:
    for extension, (signature, _type) in SIGNATURES.items():
        if contenu.startswith(signature):
            return extension
    raise InvalidRequestError("La carte doit être une photo (JPEG, PNG) ou un PDF")


def type_mime(nom_fichier: str) -> str:
    return SIGNATURES[nom_fichier.rsplit(".", 1)[-1]][1]


def pmr_actif(user: Utilisateur, jour: date) -> bool:
    """L'usager a-t-il droit aux places PMR ce jour-là ?

    Il faut une carte vérifiée (besoin_pmr n'est activé que par une
    validation) et encore valable à la date de la réservation. Pendant le
    renouvellement d'une carte, l'accès en cours reste valable jusqu'à la
    décision. Une date de fin absente correspond aux comptes repris d'avant la
    vérification des cartes.
    """
    if not user.besoin_pmr:
        return False
    return user.date_fin_validite_pmr is None or user.date_fin_validite_pmr >= jour


def effacer_justificatif(user: Utilisateur) -> None:
    """Supprime la photo de la carte du disque, si elle existe encore."""
    if user.justificatif_pmr:
        (_dossier() / user.justificatif_pmr).unlink(missing_ok=True)
        user.justificatif_pmr = None


def reinitialiser(user: Utilisateur) -> None:
    """Efface toutes les données PMR du compte (renonciation, effacement RGPD)."""
    effacer_justificatif(user)
    user.besoin_pmr = False
    user.statut_pmr = "aucun"
    user.date_demande_pmr = None
    user.date_fin_declaree_pmr = None
    user.date_fin_validite_pmr = None
    user.date_verification_pmr = None
    user.id_verificateur_pmr = None
    user.motif_refus_pmr = None


def demander(
    db: Session, user: Utilisateur, date_fin_validite: date, contenu: bytes, consentement: bool
) -> Utilisateur:
    if not consentement:
        raise InvalidRequestError(
            "Votre accord est nécessaire pour que l'administration vérifie votre carte"
        )
    if user.statut_pmr == "en_attente":
        raise ConflictError("Une demande est déjà en cours de vérification")
    if date_fin_validite <= aujourd_hui():
        raise InvalidRequestError("La carte doit être encore valable")
    if not contenu:
        raise InvalidRequestError("Ajoutez une photo de votre carte")
    if len(contenu) > TAILLE_MAX:
        raise InvalidRequestError("La photo ne doit pas dépasser 5 Mo")
    extension = _format(contenu)

    # Une ancienne photo (demande refusée puis renouvelée) ne doit pas rester.
    effacer_justificatif(user)
    nom = f"{uuid.uuid4().hex}.{extension}"
    (_dossier() / nom).write_bytes(contenu)

    # Pendant la vérification, un accès déjà accordé (renouvellement de carte)
    # reste valable : ni besoin_pmr ni la date vérifiée ne changent ici.
    user.statut_pmr = "en_attente"
    user.justificatif_pmr = nom
    user.date_demande_pmr = _now()
    user.date_fin_declaree_pmr = date_fin_validite
    user.motif_refus_pmr = None
    db.commit()
    return user


def renoncer(db: Session, user: Utilisateur) -> Utilisateur:
    reinitialiser(user)
    db.commit()
    return user


def lister(db: Session, statut: str) -> list[Utilisateur]:
    return (
        db.query(Utilisateur)
        .filter(Utilisateur.statut_pmr == statut)
        .order_by(Utilisateur.date_demande_pmr)
        .all()
    )


def _demande(db: Session, id_utilisateur: int) -> Utilisateur:
    user = db.get(Utilisateur, id_utilisateur)
    if user is None:
        raise NotFoundError("Utilisateur introuvable")
    return user


def chemin_justificatif(db: Session, id_utilisateur: int) -> Path:
    user = _demande(db, id_utilisateur)
    if not user.justificatif_pmr:
        raise NotFoundError("Aucune photo de carte en attente pour ce compte")
    chemin = _dossier() / user.justificatif_pmr
    if not chemin.is_file():
        raise NotFoundError("Aucune photo de carte en attente pour ce compte")
    return chemin


def _en_attente(db: Session, id_utilisateur: int) -> Utilisateur:
    user = _demande(db, id_utilisateur)
    if user.statut_pmr != "en_attente":
        raise ConflictError("Aucune demande PMR en attente pour ce compte")
    return user


def valider(
    db: Session, admin: Utilisateur, id_utilisateur: int, date_fin_validite: date
) -> Utilisateur:
    if date_fin_validite <= aujourd_hui():
        raise InvalidRequestError("La carte doit être encore valable")
    user = _en_attente(db, id_utilisateur)
    effacer_justificatif(user)
    user.statut_pmr = "verifie"
    user.besoin_pmr = True
    user.date_fin_validite_pmr = date_fin_validite
    user.date_verification_pmr = _now()
    user.id_verificateur_pmr = admin.id_utilisateur
    user.motif_refus_pmr = None
    db.commit()
    return user


def refuser(db: Session, admin: Utilisateur, id_utilisateur: int, motif: str) -> Utilisateur:
    user = _en_attente(db, id_utilisateur)
    effacer_justificatif(user)
    user.statut_pmr = "refuse"
    user.besoin_pmr = False
    user.date_verification_pmr = _now()
    user.id_verificateur_pmr = admin.id_utilisateur
    user.motif_refus_pmr = motif
    db.commit()
    return user
