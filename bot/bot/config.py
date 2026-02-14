import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    bot_token: str
    database_url: str

    class Config:
        env_file = ".env"
        extra = "ignore"


def get_settings() -> Settings:
    return Settings(
        bot_token=os.environ["BOT_TOKEN"],
        database_url=os.environ["DATABASE_URL"],
    )
