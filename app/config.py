from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
APPROVED_DOCS_DIR = DATA_DIR / "approved_docs"
SESSIONS_DIR = DATA_DIR / "sessions"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    baseten_api_key: str = ""
    baseten_model: str = "deepseek-ai/DeepSeek-V3.1"
    baseten_base_url: str = "https://inference.baseten.co/v1/chat/completions"

    you_api_key: str = ""
    you_base_url: str = "https://ydc-index.io/v1/search"

    veris_api_key: str = ""
    veris_base_url: str = "https://api.veris.ai/v1"

    voicerun_api_key: str = ""

    google_application_credentials: str = ""

    mock_mode: bool = True


settings = Settings()
