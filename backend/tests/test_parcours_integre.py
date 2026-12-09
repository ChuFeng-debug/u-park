"""Parcours intégré : les 4 critères d'acceptation enchaînés, de bout en bout.

Les autres fichiers testent chaque règle isolément. Ici, on rejoue le
scénario de la démonstration en ne passant que par l'API publique, comme le
fait le front : inscription d'une étudiante, réservation, annulation, blocage
de zone par l'administration, tableau de bord, puis tentative de modifier les
règles sans en avoir le droit.
"""

import uuid
from datetime import datetime, timedelta

from tests.test_back_office import _blocage_payload
from tests.test_disponibilites import _creneau, _zone_libres
from tests.test_reservations import PARIS, _create_place, _slot


def test_parcours_integre_des_4_criteres(client, make_user):
    admin = make_user("administrateur")  # comptes et statistiques
    gestion = make_user("gestionnaire")  # zones, blocages
    place = _create_place(client, gestion)  # zone ouverte de 7 h à 20 h, une seule place
    creneau = _creneau(10)  # demain, 10 h - 12 h (heure de Paris)

    # Une étudiante s'inscrit elle-même, puis se connecte.
    email = f"alice-{uuid.uuid4().hex[:8]}@campus.fr"
    inscription = client.post(
        "/auth/register",
        json={
            "email": email,
            "password": "motdepasse123",
            "nom_utilisateur": "Martin",
            "prenom_utilisateur": "Alice",
            "role": "etudiant",
        },
    )
    assert inscription.status_code == 201
    jeton = client.post("/auth/login", data={"username": email, "password": "motdepasse123"})
    alice = {"Authorization": f"Bearer {jeton.json()['access_token']}"}

    # --- Critère 1 : réserver une place libre, la retrouver, l'annuler ---
    assert _zone_libres(client, place["id_zone"], creneau) == 1
    reservation = client.post(
        "/reservations", json={"id_place": place["id_place"], **_slot(10)}, headers=alice
    )
    assert reservation.status_code == 201
    id_resa = reservation.json()["id_reservation"]
    assert reservation.json()["statut_reservation"] == "confirmee"
    assert id_resa in [r["id_reservation"] for r in client.get("/reservations", headers=alice).json()]
    assert _zone_libres(client, place["id_zone"], creneau) == 0

    annulation = client.patch(f"/reservations/{id_resa}/annuler", json={}, headers=alice)
    assert annulation.status_code == 200
    assert annulation.json()["statut_reservation"] == "annulee"
    assert _zone_libres(client, place["id_zone"], creneau) == 1

    # --- Critère 2 : le gestionnaire des zones bloque la zone et voit l'impact ---
    id_resa_2 = client.post(
        "/reservations", json={"id_place": place["id_place"], **_slot(10)}, headers=alice
    ).json()["id_reservation"]
    blocage = client.post("/blocages", json=_blocage_payload(place["id_zone"]), headers=gestion)
    assert blocage.status_code == 201
    assert blocage.json()["reservations_annulees"] == 1

    detail = client.get(f"/reservations/{id_resa_2}", headers=alice).json()
    assert detail["statut_reservation"] == "annulee"
    assert detail["motif_annulation"].startswith("Zone bloquée")
    assert _zone_libres(client, place["id_zone"], creneau) == 0
    nouvel_essai = client.post(
        "/reservations", json={"id_place": place["id_place"], **_slot(10)}, headers=alice
    )
    assert nouvel_essai.status_code == 409
    assert nouvel_essai.json()["detail"] == "Zone bloquée ou inconnue sur ce créneau"

    # --- Critère 3 : le tableau de bord reflète ces réservations et annulations ---
    id_parking = client.get(f"/zones/{place['id_zone']}").json()["id_parking"]
    demain = (datetime.now(PARIS) + timedelta(days=1)).date().isoformat()
    stats = client.get(
        "/admin/statistiques",
        params={"du": demain, "au": demain, "id_parking": id_parking},
        headers=admin,
    )
    assert stats.status_code == 200
    totaux = stats.json()["totaux"]
    assert (totaux["reservations"], totaux["annulees"], totaux["honorees"]) == (2, 2, 0)
    assert totaux["taux_annulation"] == 1.0

    # --- Critère 4 : l'étudiante ne peut ni modifier les règles ni voir le tableau de bord ---
    regle = client.post(
        "/regles-acces",
        json={
            "id_zone": place["id_zone"],
            "libelle_regle": "Zone pirate",
            "niveau_priorite": 1,
            "date_debut_validite": demain,
            "roles": ["etudiant"],
        },
        headers=alice,
    )
    assert regle.status_code == 403
    assert client.get("/admin/statistiques", headers=alice).status_code == 403
    assert client.post("/blocages", json=_blocage_payload(place["id_zone"]), headers=alice).status_code == 403
