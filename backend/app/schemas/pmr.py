from datetime import date

from pydantic import BaseModel, Field

from app.schemas.types import UtcDatetime


class PmrDemandeOut(BaseModel):
    """Demande d'accès PMR vue par l'administrateur : le strict nécessaire
    pour identifier la personne et vérifier sa carte."""

    id_utilisateur: int
    nom_utilisateur: str
    prenom_utilisateur: str
    statut_pmr: str
    date_demande_pmr: UtcDatetime | None
    date_fin_declaree_pmr: date | None
    date_fin_validite_pmr: date | None
    date_verification_pmr: UtcDatetime | None
    motif_refus_pmr: str | None
    a_justificatif: bool


class PmrValidation(BaseModel):
    date_fin_validite: date


class PmrRefus(BaseModel):
    motif: str = Field(min_length=3, max_length=255)
