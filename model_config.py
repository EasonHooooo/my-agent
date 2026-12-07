import os
from pathlib import Path

from dotenv import dotenv_values, set_key

ENV_FILE = Path(__file__).with_name(".env")
DEFAULT_MODEL_NAME = "qwen-plus"


def get_model_config() -> dict[str, str]:
    """Read model settings from the local .env, falling back to process env vars."""
    saved_values = dotenv_values(ENV_FILE)

    def read_value(name: str, default: str = "") -> str:
        if name in saved_values:
            return saved_values[name] or ""
        return os.getenv(name, default) or ""

    return {
        "api_key": read_value("OPENAI_API_KEY"),
        "base_url": read_value("OPENAI_BASE_URL"),
        "model_name": read_value("MODEL_NAME", DEFAULT_MODEL_NAME) or DEFAULT_MODEL_NAME,
    }


def save_model_config(
    *,
    model_name: str,
    base_url: str,
    api_key: str = "",
    clear_api_key: bool = False,
) -> None:
    """Save model settings to the project-local .env file."""
    ENV_FILE.parent.mkdir(parents=True, exist_ok=True)
    set_key(ENV_FILE, "MODEL_NAME", model_name.strip())
    set_key(ENV_FILE, "OPENAI_BASE_URL", base_url.strip())

    if clear_api_key:
        set_key(ENV_FILE, "OPENAI_API_KEY", "")
    elif api_key.strip():
        set_key(ENV_FILE, "OPENAI_API_KEY", api_key.strip())
