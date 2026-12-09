"""verification de la carte pmr

L'accès aux places PMR n'est plus déclaratif : l'usager dépose une photo de sa
carte mobilité inclusion, un administrateur la vérifie, puis la photo est
supprimée. Les comptes déjà marqués PMR sont repris comme vérifiés, sans date
de fin de validité connue.

Revision ID: 8b2e3d4c5f60
Revises: 7a1d2c3b4e5f
Create Date: 2026-12-09 23:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "8b2e3d4c5f60"
down_revision: str | Sequence[str] | None = "7a1d2c3b4e5f"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "utilisateur",
        sa.Column("statut_pmr", sa.String(20), nullable=False, server_default="aucun"),
    )
    op.add_column("utilisateur", sa.Column("date_demande_pmr", sa.DateTime(), nullable=True))
    op.add_column("utilisateur", sa.Column("date_fin_declaree_pmr", sa.Date(), nullable=True))
    op.add_column("utilisateur", sa.Column("date_fin_validite_pmr", sa.Date(), nullable=True))
    op.add_column("utilisateur", sa.Column("date_verification_pmr", sa.DateTime(), nullable=True))
    op.add_column(
        "utilisateur",
        sa.Column(
            "id_verificateur_pmr",
            sa.Integer(),
            sa.ForeignKey("utilisateur.id_utilisateur", name="fk_utilisateur_verificateur_pmr"),
            nullable=True,
        ),
    )
    op.add_column("utilisateur", sa.Column("motif_refus_pmr", sa.String(255), nullable=True))
    op.add_column("utilisateur", sa.Column("justificatif_pmr", sa.String(100), nullable=True))
    op.create_check_constraint(
        "ck_utilisateur_statut_pmr",
        "utilisateur",
        "statut_pmr IN ('aucun', 'en_attente', 'verifie', 'refuse')",
    )
    op.execute("UPDATE utilisateur SET statut_pmr = 'verifie' WHERE besoin_pmr")


def downgrade() -> None:
    op.drop_constraint("ck_utilisateur_statut_pmr", "utilisateur", type_="check")
    op.drop_constraint("fk_utilisateur_verificateur_pmr", "utilisateur", type_="foreignkey")
    for colonne in (
        "justificatif_pmr",
        "motif_refus_pmr",
        "id_verificateur_pmr",
        "date_verification_pmr",
        "date_fin_validite_pmr",
        "date_fin_declaree_pmr",
        "date_demande_pmr",
        "statut_pmr",
    ):
        op.drop_column("utilisateur", colonne)
