# U-Park — Données personnelles (RGPD)

Le POC fonctionne uniquement avec des **données fictives**. Ce document décrit ce que l'application ferait des données réelles et comment les droits des personnes sont mis en œuvre.

## Données collectées (minimisation)

| Donnée | Finalité | Obligatoire |
|---|---|---|
| Email | Identifiant de connexion | Oui |
| Nom, prénom | Identification par l'administration (validation visiteur, incident) | Oui |
| Mot de passe | Authentification, stocké **haché (bcrypt)**, jamais restitué | Oui |
| Rôle(s) | Droits d'accès aux zones et à l'administration | Oui |
| Accès PMR | Accès aux places PMR : statut de la demande, date de vérification, vérificateur, fin de validité de la carte | Non |
| Photo de la carte mobilité inclusion | Vérifier le droit aux places PMR. **Supprimée dès la décision** (validation ou refus) | Non (seulement pour demander l'accès PMR) |
| Réservations, passages, demandes, incidents signalés | Service rendu et statistiques d'occupation | — |

Aucune plaque d'immatriculation, aucun numéro étudiant, aucune donnée de santé détaillée n'est collecté.

## Droits des personnes

| Droit | Mise en œuvre |
|---|---|
| Information | Page « Mon compte » de l'application |
| Accès / portabilité | `GET /auth/me/export` : export JSON de toutes les données du compte |
| Rectification | `PATCH /auth/me` (nom, prénom). L'accès PMR ne se déclare pas : il se demande avec la carte (`POST /auth/me/pmr`) et se retire à tout moment (`DELETE /auth/me/pmr`), ce qui efface toutes les données PMR. |
| Effacement | `DELETE /auth/me` (mot de passe requis) : le compte est **anonymisé** (email, nom, prénom et toutes les données PMR effacés, photo de la carte comprise, mot de passe remplacé, connexion impossible), les réservations à venir et demandes en attente sont annulées. Les réservations passées sont conservées sans lien avec une personne identifiable, pour garder des statistiques justes. |

## Accès PMR : une donnée de santé

La carte mobilité inclusion révèle un handicap : c'est une **donnée de santé**, catégorie particulière au sens de l'article 9 du RGPD. Le dispositif est donc minimal :

- **Consentement explicite** : la personne coche une case avant d'envoyer sa carte ; sans elle, la demande est refusée.
- **Durée de conservation minimale** : la photo n'existe que le temps de la vérification. Elle est supprimée du serveur dès la validation ou le refus, quand la personne retire sa demande, et à l'effacement du compte.
- **Accès restreint** : seul l'administrateur des comptes peut voir la photo (pas le gestionnaire des zones). Elle n'est jamais servie publiquement, n'est pas mise en cache (`Cache-Control: no-store`), et **chaque consultation est journalisée**.
- **Ce qui reste après la décision** : le statut (vérifié ou refusé), la date de vérification, l'identifiant du vérificateur, la fin de validité de la carte et, en cas de refus, le motif (visible par la personne, jamais écrit dans le journal).
- **Contrôle des fichiers** : seuls les JPEG, PNG et PDF de 5 Mo au plus sont acceptés, reconnus à leur contenu et non à leur nom.
- **Fin de validité** : l'accès aux places PMR s'arrête automatiquement après la date de fin de validité vérifiée.

## Traçabilité

Les actions importantes (connexion, réservation, annulation, passage, blocage, règle d'accès, demande visiteur, incident, demande, consultation de la carte, validation et refus d'accès PMR, administration des comptes, export et suppression RGPD) sont écrites dans la table `trace` avec l'identifiant technique de l'auteur, l'entité visée et un détail court. On n'y écrit **jamais** d'email, de nom, de mot de passe ni de texte libre saisi par l'utilisateur ; pour une modification, seuls les noms des champs modifiés sont journalisés. Le journal est consultable par les administrateurs (`GET /admin/traces`).

## Limites connues

- Pas de purge automatique : la durée de conservation proposée (12 mois pour le journal, 3 ans d'inactivité pour un compte) n'est pas encore appliquée par un traitement planifié.
- Les comptes de démonstration et simulés (`*@campus.fr`) sont fictifs.
