from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Utilisateur(Base):
    __tablename__ = "utilisateur"

    id_utilisateur: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(150), nullable=False, unique=True)
    mot_de_passe_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    nom_utilisateur: Mapped[str] = mapped_column(String(80), nullable=False)
    prenom_utilisateur: Mapped[str] = mapped_column(String(80), nullable=False)
    statut_compte: Mapped[str] = mapped_column(String(20), nullable=False)
    # Accès aux places PMR, accordé seulement après vérification de la carte
    # mobilité inclusion par un administrateur (voir app/services/pmr.py).
    besoin_pmr: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    date_creation_compte: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    # Demande d'accès PMR : aucun, en_attente, verifie ou refuse.
    statut_pmr: Mapped[str] = mapped_column(
        String(20), nullable=False, default="aucun", server_default="aucun"
    )
    date_demande_pmr: Mapped[datetime | None] = mapped_column(DateTime)
    # Fin de validité annoncée par l'usager dans sa demande, à confirmer.
    date_fin_declaree_pmr: Mapped[date | None] = mapped_column(Date)
    # Fin de validité vérifiée par l'administrateur : l'accès PMR s'arrête après.
    date_fin_validite_pmr: Mapped[date | None] = mapped_column(Date)
    date_verification_pmr: Mapped[datetime | None] = mapped_column(DateTime)
    id_verificateur_pmr: Mapped[int | None] = mapped_column(
        ForeignKey("utilisateur.id_utilisateur")
    )
    motif_refus_pmr: Mapped[str | None] = mapped_column(String(255))
    # Nom du fichier de la photo de la carte, le temps de la vérification
    # seulement : il est supprimé dès la décision (validation ou refus).
    justificatif_pmr: Mapped[str | None] = mapped_column(String(100))
