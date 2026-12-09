from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    jwt_secret: str
    jwt_expiry_minutes: int = 60
    groq_api_key: str

    class Config:
        env_file = ".env"

settings = Settings()