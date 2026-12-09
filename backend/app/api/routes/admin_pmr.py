"""Vérification des cartes mobilité inclusion, par l'administrateur des comptes."""

from typing import Literal

from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.db.session import get_db
from app.models import Utilisateur
from app.schemas.pmr import PmrDemandeOut, PmrRefus, PmrValidation
from app.services import pmr as pmr_service
from app.services.journal import journaliser

router = APIRouter(prefix="/admin/pmr", tags=["administration"])


def _to_out(user: Utilisateur) -> PmrDemandeOut:
    return PmrDemandeOut(
        id_utilisateur=user.id_utilisateur,
        nom_utilisateur=user.nom_utilisateur,
        prenom_utilisateur=user.prenom_utilisateur,
        statut_pmr=user.statut_pmr,
        date_demande_pmr=user.date_demande_pmr,
        date_fin_declaree_pmr=user.date_fin_declaree_pmr,
        date_fin_validite_pmr=user.date_fin_validite_pmr,
        date_verification_pmr=user.date_verification_pmr,
        motif_refus_pmr=user.motif_refus_pmr,
        a_justificatif=user.justificatif_pmr is not None,
    )


@router.get("", response_model=list[PmrDemandeOut])
def lister_demandes(
    statut: Literal["en_attente", "verifie", "refuse"] = Query(default="en_attente"),
    db: Session = Depends(get_db),
    admin: Utilisateur = Depends(require_roles("administrateur")),
) -> list[PmrDemandeOut]:
    return [_to_out(user) for user in pmr_service.lister(db, statut)]


@router.get("/{id_utilisateur}/justificatif")
def voir_justificatif(
    id_utilisateur: int,
    db: Session = Depends(get_db),
    admin: Utilisateur = Depends(require_roles("administrateur")),
) -> FileResponse:
    """Photo de la carte, le temps de la vérification. Chaque consultation est
    journalisée ; la réponse ne doit pas être gardée en cache."""
    chemin = pmr_service.chemin_justificatif(db, id_utilisateur)
    journaliser(db, admin.id_utilisateur, "pmr.consultation_justificatif", "utilisateur",
                id_utilisateur)
    return FileResponse(
        chemin,
        media_type=pmr_service.type_mime(chemin.name),
        headers={"Cache-Control": "no-store", "Content-Disposition": "inline"},
    )


@router.post("/{id_utilisateur}/valider", response_model=PmrDemandeOut)
def valider_demande(
    id_utilisateur: int,
    payload: PmrValidation,
    db: Session = Depends(get_db),
    admin: Utilisateur = Depends(require_roles("administrateur")),
) -> PmrDemandeOut:
    user = pmr_service.valider(db, admin, id_utilisateur, payload.date_fin_validite)
    journaliser(db, admin.id_utilisateur, "pmr.validation", "utilisateur", id_utilisateur)
    return _to_out(user)


@router.post("/{id_utilisateur}/refuser", response_model=PmrDemandeOut)
def refuser_demande(
    id_utilisateur: int,
    payload: PmrRefus,
    db: Session = Depends(get_db),
    admin: Utilisateur = Depends(require_roles("administrateur")),
) -> PmrDemandeOut:
    user = pmr_service.refuser(db, admin, id_utilisateur, payload.motif)
    # Le motif est un texte libre : il n'est jamais écrit dans le journal.
    journaliser(db, admin.id_utilisateur, "pmr.refus", "utilisateur", id_utilisateur)
    return _to_out(user)

