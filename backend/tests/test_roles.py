"""Séparation des rôles de gestion.

L'administrateur gère les comptes (utilisateurs, rôles, journal, statistiques).
Le gestionnaire des zones gère tout ce qui touche aux places. Aucun des deux
ne peut faire le travail de l'autre, et aucun ne s'obtient par inscription.
"""

from tests.test_auth import _register
from tests.test_reservations import _create_place, _slot

# Routes réservées au gestionnaire des zones.
ROUTES_ZONES = [
    ("POST", "/parkings", {"nom_parking": "P-test", "localisation_parking": "Campus"}),
    ("GET", "/blocages", None),
    ("GET", "/regles-acces", None),
    ("GET", "/demandes-visiteurs", None),
    ("GET", "/incidents", None),
    ("GET", "/admin/reservations", None),
    ("POST", "/admin/reservations/no-shows", None),
]

# Routes réservées à l'administrateur des comptes.
ROUTES_COMPTES = [
    ("GET", "/admin/utilisateurs", None),
    ("GET", "/admin/traces", None),
    ("GET", "/admin/statistiques", None),
]


def _call(client, method, url, body, headers):
    return client.request(method, url, json=body, headers=headers)


def test_admin_cannot_manage_zones(client, make_user):
    admin = make_user("administrateur")
    for method, url, body in ROUTES_ZONES:
        assert _call(client, method, url, body, admin).status_code == 403, url


def test_gestionnaire_cannot_manage_accounts(client, make_user):
    gestion = make_user("gestionnaire")
    for method, url, body in ROUTES_COMPTES:
        assert _call(client, method, url, body, gestion).status_code == 403, url


def test_each_role_keeps_its_own_routes(client, make_user):
    admin, gestion = make_user("administrateur"), make_user("gestionnaire")
    for method, url, body in ROUTES_COMPTES:
        assert _call(client, method, url, body, admin).status_code == 200, url
    for method, url, body in ROUTES_ZONES:
        assert _call(client, method, url, body, gestion).status_code in (200, 201), url


def test_gestionnaire_cannot_be_chosen_at_signup(client):
    assert _register(client, role="gestionnaire").status_code == 403


def test_admin_can_appoint_a_gestionnaire(client, make_user):
    admin = make_user("administrateur")
    id_user = _register(client).json()["id_utilisateur"]

    promoted = client.patch(
        f"/admin/utilisateurs/{id_user}", json={"roles": ["gestionnaire"]}, headers=admin
    )
    assert promoted.status_code == 200
    assert promoted.json()["roles"] == ["gestionnaire"]


def test_gestionnaire_is_not_bound_by_access_rules(client, make_user):
    """Comme l'administrateur avant lui, le gestionnaire réserve partout (PMR compris)."""
    gestion = make_user("gestionnaire")
    place = _create_place(client, gestion, type_place="pmr")
    response = client.post(
        "/reservations", json={"id_place": place["id_place"], **_slot()}, headers=gestion
    )
    assert response.status_code == 201
