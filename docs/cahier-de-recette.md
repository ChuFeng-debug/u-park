# U-Park — Plan de tests et cahier de recette

Story du backlog : [Q-07](backlog.md#qualité-et-livraison).

## 1. Plan de tests

U-Park est vérifié à trois niveaux.

| Niveau | Outil | Ce qui est vérifié | Lancement |
|---|---|---|---|
| Tests automatisés de l'API | pytest (61 tests) | Règles métier, droits par rôle, RGPD, statistiques. Les 4 critères d'acceptation du cahier des charges. | `cd backend && pytest` |
| Tests automatisés du front | Vitest | Pages protégées par rôle, formatage des dates et des taux | `cd frontend && npm test` |
| Recette manuelle | ce document | Les parcours complets dans le navigateur, du point de vue d'un usager | à la main, avant chaque soutenance |

- Les tests automatisés tournent sur une **base dédiée** (`upark_test`), recréée à chaque lancement : ils ne touchent jamais aux données de démonstration.
- L'**intégration continue** (GitHub Actions, `.github/workflows/ci.yml`) lance le lint et tous les tests automatisés à chaque pull request.
- La recette manuelle ci-dessous se fait sur le **jeu de démonstration**. Le recharger avant de commencer :
  ```bash
  docker compose exec backend python -m app.seed.seed_data
  ```

**Attention aux créneaux :** dans le jeu de démonstration, ces comptes ont déjà des réservations demain : Alice de 8 h à 12 h, Karim de 9 h à 17 h, Marc de 8 h à 18 h. Une deuxième réservation au même moment est refusée (« Vous avez déjà une réservation sur ce créneau »). Les scénarios utilisent donc les créneaux indiqués.

**Comptes de démonstration** (mot de passe commun `motdepasse123`) :

| Profil | Compte |
|---|---|
| Étudiante | `alice.etudiante@campus.fr` |
| Étudiant PMR | `karim.pmr@campus.fr` |
| Personnel | `marc.personnel@campus.fr` |
| Visiteuse | `julie.visiteuse@campus.fr` |
| Gestionnaire des zones | `gestion@campus.fr` |
| Administrateur des comptes | `admin@campus.fr` |

## 2. Scénarios de recette

Colonne **Type** : N = cas normal, E = cas d'erreur, D = droits insuffisants. Les colonnes **Résultat obtenu**, **Date** et **Testeur** se remplissent à chaque campagne de recette.

| ID | Type | Scénario | Étapes | Résultat attendu | Test automatisé lié | Résultat obtenu | Date | Testeur |
|---|---|---|---|---|---|---|---|---|
| R-01 | N | Installer sur une machine propre | Cloner le dépôt, copier `.env.example` en `.env` (racine et `frontend/`), `docker compose up -d --build`, puis lancer le seed | Front sur http://localhost:5173, API sur http://localhost:8000/health (`{"status":"ok"}`), Swagger sur `/docs` | `test_health` | **OK (partiel)** : /health {'status': 'ok'}, front 200, /docs 200 (stack déjà installée : installation sur machine propre non rejouée) | 05/12/2026 | script API |
| R-02 | N | Consulter le catalogue sans compte | Ouvrir le catalogue sans être connecté | Les 6 parkings et leurs zones s'affichent, avec horaires et places libres | `test_list_parkings_is_public` | **OK** : 6 parkings, 11 zones avec places libres et horaires, sans connexion | 05/12/2026 | script API |
| R-03 | E | Se connecter avec un mauvais mot de passe | Connexion avec `alice.etudiante@campus.fr` et un faux mot de passe | Message « Email ou mot de passe incorrect », pas de connexion | `test_login_wrong_password` | **OK** : 401 « Email ou mot de passe incorrect » | 05/12/2026 | script API |
| R-04 | N | **Réserver une place** (critère 1) | En Alice : choisir demain 14 h – 16 h, ouvrir une zone ouverte à tous, réserver une place | Réservation confirmée, visible dans « Mes réservations » ; la zone affiche une place libre de moins sur ce créneau | `test_create_and_list_reservation` | **OK** : 201 confirmée, place DA-003 (zone Aérien), dans « Mes réservations » ; places libres 53 → 52 | 05/12/2026 | script API |
| R-05 | N | **Annuler une réservation** (critère 1) | En Alice : dans « Mes réservations », annuler la réservation de R-04 | Statut « annulée » ; la place redevient libre sur ce créneau | `test_cancel_reservation`, `test_cancellation_frees_the_slot` | **OK** : 200 statut « annulee » ; places libres revenues à 53 | 05/12/2026 | script API |
| R-06 | E | Réserver une place déjà prise | Alice réserve une place demain 7 h – 8 h ; Karim tente la même place sur ce créneau | Refus avec le message « Place déjà réservée sur ce créneau » | `test_overlapping_reservation_rejected` | **OK** : Alice 201 ; Karim 409 « Place déjà réservée sur ce créneau » | 05/12/2026 | script API |
| R-07 | E | Réserver hors des horaires | En Alice : choisir un créneau à 21 h | Refus : « Créneau hors des horaires de la zone (07:00 – 20:00) » | `test_slot_outside_opening_hours_rejected` | **OK** : 400 « Créneau hors des horaires de la zone (07:00 – 20:00) » | 05/12/2026 | script API |
| R-08 | D | Zone réservée au personnel | Demain 18 h – 19 h : Alice tente de réserver dans une zone réservée aux personnels ; Marc fait de même | Alice ne peut pas réserver (« Votre profil n'a pas accès à cette zone ») ; Marc réserve | `test_access_rule_restricts_zone_to_target_roles` | **OK** : zone « Personnels » : Alice 403 « Votre profil n'a pas accès à cette zone » ; Marc 201 | 05/12/2026 | script API |
| R-09 | D | Place PMR | Demain 19 h – 20 h : Alice tente de réserver une place PMR ; Karim fait de même | Alice est refusée (« Place réservée aux personnes à mobilité réduite ») ; Karim réserve | `test_pmr_place_requires_pmr_need` | **OK** : place PMR DA-001 : Alice 403 « Place réservée aux personnes à mobilité réduite » ; Karim 201 | 05/12/2026 | script API |
| R-10 | N | **Bloquer une zone** (critère 2) | Alice réserve une place ; la gestionnaire bloque cette zone sur le créneau, avec un motif | La réservation d'Alice passe « annulée » avec le motif « Zone bloquée : … » ; la zone affiche 0 place libre sur la période | `test_blocage_cancels_overlapping_reservations`, `test_blocage_makes_zone_unavailable_on_its_period` | **OK** : blocage 201, 1 réservation(s) annulée(s) ; Alice « annulee », motif « Zone bloquée : Recette : travaux » ; places libres 0 | 05/12/2026 | script API |
| R-11 | N | Demande d'un visiteur | Julie dépose une demande ; la gestionnaire la valide (place automatique) | La demande passe « validée » et Julie voit sa place dans « Mes demandes » | `test_visitor_request_auto_assigns_a_place` | **OK** : demande 201 « en_attente » ; validation 200 ; chez Julie « validee », réservation n° 55641 | 05/12/2026 | script API |
| R-12 | N | **Tableau de bord** (critère 3) | En admin : ouvrir le tableau de bord sur les 30 derniers jours, puis filtrer sur un parking | Taux d'occupation, réservations, annulations et no-shows affichés ; les chiffres changent avec le filtre ; en étendant la période jusqu'à demain, l'annulation de R-05 est comptée ce jour-là | `test_statistics_reflect_dataset` | **OK** : 30 j : 23951 réservations, 1844 annulations, 1221 no-shows, occupation 27.1% ; filtre parking : 2173 ; demain sur ce parking : 2 annulations (dont R-05 et R-10) | 05/12/2026 | script API |
| R-13 | D | **Modifier les règles sans être admin** (critère 4) | En Alice : ouvrir `/admin` ; puis dans Swagger (`/docs`), se connecter en Alice et appeler `POST /regles-acces` | Page « Accès refusé » ; l'API répond 403 « Droits insuffisants » | `test_simple_user_cannot_modify_parking_rules` | **OK** : API : statistiques 403, POST /regles-acces 403 « Droits insuffisants » ; page /admin couverte par le test front RoleRoute | 05/12/2026 | script API |
| R-14 | N | Exporter ses données (RGPD) | En Alice : « Mon compte », exporter mes données | Un fichier JSON avec le profil et les réservations, **sans** le mot de passe | `test_export_contains_user_data_without_password` | **OK** : 200, clés ['date_export', 'demandes_visiteurs', 'incidents_signales', 'profil', 'reservations', 'roles'], aucun champ mot de passe | 05/12/2026 | script API |
| R-15 | N | Supprimer son compte (RGPD) | S'inscrire avec un compte de test, réserver, puis supprimer le compte dans « Mon compte » | Le compte est fermé : la reconnexion échoue ; ses réservations à venir sont annulées | `test_delete_account_anonymizes_and_cancels_future_reservations` | **OK** : inscription 201, réservation 201, suppression 204, reconnexion 401, réservation à venir annulée : oui | 05/12/2026 | script API |
| R-16 | D | Vérification de la carte PMR | Alice dépose une photo de sa carte mobilité inclusion dans « Mon compte » ; elle tente de réserver une place PMR ; l'admin (`admin@campus.fr`, onglet « Accès PMR ») consulte la carte et valide ; Alice réserve à nouveau | Avant validation : refus (« Place réservée aux personnes à mobilité réduite ») ; après : réservation confirmée ; la photo n'est plus consultable après la décision | `test_request_then_validation_gives_pmr_access` | | | |

## 3. Bilan de la campagne

| Campagne | Date | Testeur | Scénarios OK | Anomalies |
|---|---|---|---|---|
| 1 | 05/12/2026 | script API, sur le jeu de démonstration | 15 / 15 (R-01 partiel) | Aucune anomalie de l'application. Défaut du cahier corrigé : les créneaux de 8 h – 10 h tombaient sur des réservations déjà présentes dans le jeu de démo. |
| 2 | [date] | [prénom] | [..] / 15 | [..] |

**Campagne 1 :** les scénarios ont été joués par un script, en appelant l'API comme le fait le front. Deux points restent à faire **à la main** : la vérification visuelle dans le navigateur (campagne 2), et R-01 sur une machine où le projet n'est pas encore installé.

Chaque anomalie trouvée devient une story du [backlog](backlog.md).
