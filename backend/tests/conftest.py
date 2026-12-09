import os
import tempfile
import uuid
from datetime import UTC
from pathlib import Path

os.environ.setdefault("POSTGRES_HOST", "localhost")
os.environ.setdefault("POSTGRES_PORT", "5433")

# Les tests tournent sur une base à part, jamais sur la base de développement :
# avant, ils y laissaient des parkings et des comptes de test qui polluaient la
# démonstration. On FORCE la valeur (et non setdefault) pour qu'un POSTGRES_DB
# hérité de l'environnement ne redirige pas les tests vers la base de dev.
TEST_DB = os.environ.get("TEST_POSTGRES_DB", "upark_test")
os.environ["POSTGRES_DB"] = TEST_DB
# Les photos de carte PMR des tests vont dans un dossier temporaire.
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="upark-tests-")

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.main import app  # noqa: E402

BACKEND_DIR = Path(__file__).resolve().parents[1]


def pytest_sessionstart(session):
    """Recrée la base de test à vide puis applique toutes les migrations.

    Repartir d'une base neuve à chaque lancement rend les tests
    reproductibles : ils ne dépendent ni des données de démo ni des
    exécutions précédentes.
    """
    assert settings.postgres_db == TEST_DB, "les tests doivent viser la base de test"
    admin_url = settings.database_url.rsplit("/", 1)[0] + "/postgres"
    engine = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with engine.connect() as conn:
        conn.execute(text(f'DROP DATABASE IF EXISTS "{TEST_DB}" WITH (FORCE)'))
        conn.execute(text(f'CREATE DATABASE "{TEST_DB}"'))
    engine.dispose()

    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(config, "head")


@pytest.fixture()
def client():
    return TestClient(app)


@pytest.fixture()
def make_user(client):
    """Crée un compte directement en base (utile pour les rôles non
    accessibles à l'inscription) et renvoie ses en-têtes d'authentification."""
    from datetime import datetime

    from app.core.security import hash_password
    from app.db.session import SessionLocal
    from app.models import AttributionRole, Utilisateur

    def _make(role: str = "etudiant", besoin_pmr: bool = False) -> dict[str, str]:
        email = f"test-{uuid.uuid4().hex[:10]}@campus.fr"
        now = datetime.now(UTC)
        with SessionLocal() as db:
            user = Utilisateur(
                email=email,
                mot_de_passe_hash=hash_password("motdepasse123"),
                nom_utilisateur="Test",
                prenom_utilisateur="User",
                statut_compte="actif",
                besoin_pmr=besoin_pmr,
                # Un compte PMR de test a une carte déjà vérifiée.
                statut_pmr="verifie" if besoin_pmr else "aucun",
                date_creation_compte=now,
            )
            db.add(user)
            db.flush()
            db.add(
                AttributionRole(
                    id_utilisateur=user.id_utilisateur, code_role=role, date_attribution=now.date()
                )
            )
            db.commit()
        login = client.post("/auth/login", data={"username": email, "password": "motdepasse123"})
        return {"Authorization": f"Bearer {login.json()['access_token']}"}

    return _make
