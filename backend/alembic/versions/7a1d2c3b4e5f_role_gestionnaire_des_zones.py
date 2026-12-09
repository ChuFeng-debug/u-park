"""role gestionnaire des zones

L'administrateur ne gère plus que les comptes (utilisateurs, rôles, journal,
statistiques). Un nouveau rôle, le gestionnaire des zones, gère tout ce qui
touche aux places : parkings, zones, places, blocages, règles d'accès,
réservations, incidents et demandes des visiteurs.

Revision ID: 7a1d2c3b4e5f
Revises: c6928a8fb982
Create Date: 2026-12-09 21:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "7a1d2c3b4e5f"
down_revision: str | Sequence[str] | None = "c6928a8fb982"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

role_table = sa.table(
    "role",
    sa.column("code_role", sa.String),
    sa.column("libelle_role", sa.String),
    sa.column("description_role", sa.String),
)


def upgrade() -> None:
    op.bulk_insert(
        role_table,
        [
            {
                "code_role": "gestionnaire",
                "libelle_role": "Gestionnaire des zones",
                "description_role": "Gère les parkings, zones, places, blocages, règles d'accès, "
                "réservations, incidents et demandes des visiteurs",
            }
        ],
    )
    op.execute(
        "UPDATE role SET description_role = 'Gère les comptes : utilisateurs, rôles, journal "
        "et statistiques' WHERE code_role = 'administrateur'"
    )


def downgrade() -> None:
    op.execute("DELETE FROM cible_role WHERE code_role = 'gestionnaire'")
    op.execute("DELETE FROM attribution_role WHERE code_role = 'gestionnaire'")
    op.execute("DELETE FROM role WHERE code_role = 'gestionnaire'")
    op.execute(
        "UPDATE role SET description_role = 'Administrateur de parking' "
        "WHERE code_role = 'administrateur'"
    )
