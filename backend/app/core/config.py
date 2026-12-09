from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_user: str = "upark"
    postgres_password: str = "upark_dev_password"
    postgres_db: str = "upark"
    postgres_host: str = "db"
    postgres_port: int = 5432

    secret_key: str = "dev-secret-key-change-me"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    # Fuseau dans lequel sont exprimés les horaires d'ouverture des zones.
    campus_timezone: str = "Europe/Paris"

    # Une réservation sans passage à l'entrée devient "no_show" passé ce délai.
    no_show_delai_minutes: int = 30
    # Le passage est accepté à partir de ce délai avant le début du créneau.
    passage_avance_minutes: int = 15

    cors_origins: list[str] = ["http://localhost:5173"]

    # Dossier des photos de carte PMR en attente de vérification. Jamais servi
    # directement : seul un administrateur y accède, via l'API.
    upload_dir: str = "uploads"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+psycopg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


settings = Settings()
