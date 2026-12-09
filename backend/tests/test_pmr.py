"""Vérification de la carte mobilité inclusion pour l'accès aux places PMR."""

import os
from datetime import datetime, timedelta
from pathlib import Path

from tests.test_reservations import PARIS, _create_place, _slot
from tests.test_rgpd_tracabilite import _register, _traces

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 200


def _jour(decalage: int) -> str:
    return (datetime.now(PARIS).date() + timedelta(days=decalage)).isoformat()


def _demander(client, headers, *, fin=None, consentement="true", contenu=PNG, nom="carte.png"):
    return client.post(
        "/auth/me/pmr",
        data={"date_fin_validite": fin or _jour(365), "consentement": consentement},
        files={"justificatif": (nom, contenu, "application/octet-stream")},
        headers=headers,
    )


def _photos() -> list[Path]:
    dossier = Path(os.environ["UPLOAD_DIR"]) / "pmr"
    return list(dossier.glob("*")) if dossier.exists() else []


def _id(client, headers) -> int:
    return client.get("/auth/me", headers=headers).json()["id_utilisateur"]


def _reserver(client, headers, place, jours=1):
    return client.post(
        "/reservations",
        json={"id_place": place["id_place"], **_slot(days_from_now=jours)},
        headers=headers,
    )


def test_request_then_validation_gives_pmr_access(client, make_user):
    admin = make_user("administrateur")
    place = _create_place(client, make_user("gestionnaire"), type_place="pmr")
    _, headers = _register(client)
    id_user = _id(client, headers)
    assert _reserver(client, headers, place).status_code == 403

    demande = _demander(client, headers, fin=_jour(200))
    assert demande.status_code == 200
    assert demande.json()["statut_pmr"] == "en_attente"
    assert demande.json()["besoin_pmr"] is False
    assert _reserver(client, headers, place).status_code == 403  # pas encore vérifiée

    attente = client.get("/admin/pmr", headers=admin).json()
    [ligne] = [d for d in attente if d["id_utilisateur"] == id_user]
    assert ligne["a_justificatif"] and ligne["date_fin_declaree_pmr"] == _jour(200)

    photo = client.get(f"/admin/pmr/{id_user}/justificatif", headers=admin)
    assert photo.status_code == 200
    assert photo.headers["content-type"] == "image/png"
    assert photo.headers["cache-control"] == "no-store"
    assert photo.content == PNG

    nb_photos = len(_photos())
    valide = client.post(
        f"/admin/pmr/{id_user}/valider", json={"date_fin_validite": _jour(200)}, headers=admin
    )
    assert valide.status_code == 200
    assert valide.json()["statut_pmr"] == "verifie"
    # La photo est supprimée dès la décision.
    assert len(_photos()) == nb_photos - 1
    assert client.get(f"/admin/pmr/{id_user}/justificatif", headers=admin).status_code == 404

    moi = client.get("/auth/me", headers=headers).json()
    assert moi["besoin_pmr"] is True and moi["date_fin_validite_pmr"] == _jour(200)
    assert _reserver(client, headers, place).status_code == 201


def test_refused_request_keeps_pmr_places_closed(client, make_user):
    admin = make_user("administrateur")
    place = _create_place(client, make_user("gestionnaire"), type_place="pmr")
    _, headers = _register(client)
    id_user = _id(client, headers)
    _demander(client, headers)

    refus = client.post(
        f"/admin/pmr/{id_user}/refuser", json={"motif": "Photo illisible"}, headers=admin
    )
    assert refus.status_code == 200
    moi = client.get("/auth/me", headers=headers).json()
    assert moi["statut_pmr"] == "refuse" and moi["motif_refus_pmr"] == "Photo illisible"
    assert moi["besoin_pmr"] is False
    assert client.get(f"/admin/pmr/{id_user}/justificatif", headers=admin).status_code == 404
    assert _reserver(client, headers, place).status_code == 403

    # Une nouvelle demande reste possible après un refus.
    assert _demander(client, headers).json()["statut_pmr"] == "en_attente"


def test_card_must_still_be_valid_on_the_reservation_day(client, make_user):
    admin = make_user("administrateur")
    place = _create_place(client, make_user("gestionnaire"), type_place="pmr")
    _, headers = _register(client)
    id_user = _id(client, headers)
    _demander(client, headers, fin=_jour(1))
    client.post(f"/admin/pmr/{id_user}/valider", json={"date_fin_validite": _jour(1)}, headers=admin)

    trop_tard = _reserver(client, headers, place, jours=2)
    assert trop_tard.status_code == 403
    assert "plus valable" in trop_tard.json()["detail"]
    assert _reserver(client, headers, place, jours=1).status_code == 201


def test_request_is_checked(client):
    _, headers = _register(client)
    assert _demander(client, headers, consentement="false").status_code == 400
    assert _demander(client, headers, fin=_jour(0)).status_code == 400
    assert _demander(client, headers, contenu=b"ceci n'est pas une image", nom="carte.png").status_code == 400
    trop_gros = PNG + b"0" * (5 * 1024 * 1024)
    assert _demander(client, headers, contenu=trop_gros).status_code == 400
    assert _demander(client, headers).status_code == 200
    assert _demander(client, headers).status_code == 409  # déjà en attente


def test_only_the_accounts_admin_handles_pmr_requests(client, make_user):
    _, headers = _register(client)
    _demander(client, headers)
    id_user = _id(client, headers)
    for role in ("gestionnaire", "etudiant"):
        autre = make_user(role)
        assert client.get("/admin/pmr", headers=autre).status_code == 403
        assert client.get(f"/admin/pmr/{id_user}/justificatif", headers=autre).status_code == 403
        url = f"/admin/pmr/{id_user}/valider"
        assert client.post(url, json={"date_fin_validite": _jour(30)}, headers=autre).status_code == 403


def test_pmr_cannot_be_self_declared_at_signup(client):
    response = client.post(
        "/auth/register",
        json={
            "email": f"pmr-{os.urandom(4).hex()}@campus.fr",
            "password": "motdepasse123",
            "nom_utilisateur": "Martin",
            "prenom_utilisateur": "Léa",
            "role": "etudiant",
            "besoin_pmr": True,
        },
    )
    assert response.status_code == 201
    assert response.json()["besoin_pmr"] is False


def test_renouncing_erases_pmr_data_and_photo(client):
    _, headers = _register(client)
    _demander(client, headers)
    nb_photos = len(_photos())

    moi = client.delete("/auth/me/pmr", headers=headers).json()
    assert moi["statut_pmr"] == "aucun" and moi["date_fin_declaree_pmr"] is None
    assert len(_photos()) == nb_photos - 1


def test_account_deletion_erases_the_card_photo(client):
    _, headers = _register(client)
    _demander(client, headers)
    nb_photos = len(_photos())
    deleted = client.request("DELETE", "/auth/me", json={"mot_de_passe": "motdepasse123"}, headers=headers)
    assert deleted.status_code == 204
    assert len(_photos()) == nb_photos - 1


def test_pmr_actions_are_logged_without_the_refusal_reason(client, make_user):
    admin = make_user("administrateur")
    _, headers = _register(client)
    id_user = _id(client, headers)
    _demander(client, headers)
    client.get(f"/admin/pmr/{id_user}/justificatif", headers=admin)
    client.post(f"/admin/pmr/{id_user}/refuser", json={"motif": "Carte expirée en 2020"}, headers=admin)

    id_admin = _id(client, admin)
    actions = {t["type_action"] for t in _traces(client, admin, id_user)}
    assert "pmr.demande" in actions
    actions_admin = _traces(client, admin, id_admin)
    assert {"pmr.consultation_justificatif", "pmr.refus"} <= {t["type_action"] for t in actions_admin}
    assert all("2020" not in (t["detail_action"] or "") for t in actions_admin)
