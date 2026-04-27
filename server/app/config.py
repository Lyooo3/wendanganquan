from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "微链文档后端"
    app_env: str = "dev"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_cors_origins: str = Field(
        default="http://localhost:5173,http://localhost:5174,http://localhost:5175"
    )

    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_database: str = "wendanganquan"
    mysql_user: str = "root"
    mysql_password: str = ""

    storage_dir: str = "storage/uploads"

    wechat_app_id: str = "replace_me"
    wechat_app_secret: str = "replace_me"
    wechat_redirect_uri: str = "http://localhost:8000/api/auth/wechat/callback"

    @property
    def sqlalchemy_database_uri(self) -> str:
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}?charset=utf8mb4"
        )

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.app_cors_origins.split(",") if item.strip()]

    @property
    def storage_directory(self) -> Path:
        return Path(__file__).resolve().parents[1] / self.storage_dir


@lru_cache
def get_settings() -> Settings:
    return Settings()
