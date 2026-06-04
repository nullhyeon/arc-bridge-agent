from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


class MissingConfigurationError(RuntimeError):
    """Raised when required runtime configuration is not present."""


@dataclass(frozen=True)
class AppConfig:
    openai_api_key: str
    openai_model: str
    llama_cloud_api_key: str

    @classmethod
    def from_env(cls) -> "AppConfig":
        dotenv_values = _read_local_dotenv()
        missing = [
            name
            for name in ("OPENAI_API_KEY", "OPENAI_MODEL", "LLAMA_CLOUD_API_KEY")
            if not _config_value(name, dotenv_values)
        ]
        if missing:
            joined = ", ".join(missing)
            raise MissingConfigurationError(f"Missing required environment variables: {joined}")
        return cls(
            openai_api_key=_config_value("OPENAI_API_KEY", dotenv_values),
            openai_model=_config_value("OPENAI_MODEL", dotenv_values),
            llama_cloud_api_key=_config_value("LLAMA_CLOUD_API_KEY", dotenv_values),
        )


def _read_local_dotenv(path: str | Path = ".env") -> dict[str, str]:
    dotenv_path = Path(path)
    if not dotenv_path.is_file():
        return {}
    values: dict[str, str] = {}
    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, value = line.split("=", 1)
        name = name.strip().lstrip("\ufeff")
        value = value.strip().strip('"').strip("'")
        if name:
            values[name] = value
    return values


def _config_value(name: str, dotenv_values: dict[str, str]) -> str | None:
    return os.getenv(name) or dotenv_values.get(name)
