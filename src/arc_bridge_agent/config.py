from __future__ import annotations

import os
from dataclasses import dataclass


class MissingConfigurationError(RuntimeError):
    """Raised when required runtime configuration is not present."""


@dataclass(frozen=True)
class AppConfig:
    openai_api_key: str
    openai_model: str
    llama_cloud_api_key: str

    @classmethod
    def from_env(cls) -> "AppConfig":
        missing = [
            name
            for name in ("OPENAI_API_KEY", "OPENAI_MODEL", "LLAMA_CLOUD_API_KEY")
            if not os.getenv(name)
        ]
        if missing:
            joined = ", ".join(missing)
            raise MissingConfigurationError(f"Missing required environment variables: {joined}")
        return cls(
            openai_api_key=os.environ["OPENAI_API_KEY"],
            openai_model=os.environ["OPENAI_MODEL"],
            llama_cloud_api_key=os.environ["LLAMA_CLOUD_API_KEY"],
        )

