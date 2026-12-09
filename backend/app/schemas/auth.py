from datetime import date
from typing import Literal

from pydantic import BaseModel, EmailStr, Field

from app.schemas.types import UtcDatetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserRegister(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    nom_utilisateur: str
    prenom_utilisateur: str
    role: str


class UserOut(BaseModel):
    id_utilisateur: int
    email: EmailStr
    nom_utilisateur: str
    prenom_utilisateur: str
    statut_compte: str
    # Accès PMR effectif aujourd'hui : carte vérifiée et encore valable.
    besoin_pmr: bool
    statut_pmr: Literal["aucun", "en_attente", "verifie", "refuse"] = "aucun"
    date_fin_declaree_pmr: date | None = None
    date_fin_validite_pmr: date | None = None
    motif_refus_pmr: str | None = None
    roles: list[str]

    model_config = {"from_attributes": True}


class UserUpdate(BaseModel):
    nom_utilisateur: str | None = Field(default=None, min_length=1, max_length=80)
    prenom_utilisateur: str | None = Field(default=None, min_length=1, max_length=80)
    # L'accès PMR ne se déclare plus ici : il passe par la vérification de la
    # carte (POST /auth/me/pmr).


class PasswordChange(BaseModel):
    mot_de_passe_actuel: str
    nouveau_mot_de_passe: str = Field(min_length=8)


class AccountDelete(BaseModel):
    mot_de_passe: str


class UserAdminOut(UserOut):
    date_creation_compte: UtcDatetime


class UserAdminUpdate(BaseModel):
    statut_compte: Literal["actif", "suspendu"] | None = None
    roles: list[str] | None = None
