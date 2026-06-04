from arc_bridge_agent.config import AppConfig


def test_config_loads_required_keys_from_local_dotenv(monkeypatch, tmp_path):
    for name in ("OPENAI_API_KEY", "OPENAI_MODEL", "LLAMA_CLOUD_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text(
        "\n".join(
            [
                "OPENAI_API_KEY=dotenv-openai-key",
                "OPENAI_MODEL=dotenv-model",
                "LLAMA_CLOUD_API_KEY=dotenv-llama-key",
            ]
        ),
        encoding="utf-8",
    )

    config = AppConfig.from_env()

    assert config.openai_api_key == "dotenv-openai-key"
    assert config.openai_model == "dotenv-model"
    assert config.llama_cloud_api_key == "dotenv-llama-key"


def test_config_strips_utf8_bom_from_dotenv_key(monkeypatch, tmp_path):
    for name in ("OPENAI_API_KEY", "OPENAI_MODEL", "LLAMA_CLOUD_API_KEY"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text(
        "\ufeffOPENAI_API_KEY=dotenv-openai-key\n"
        "OPENAI_MODEL=dotenv-model\n"
        "LLAMA_CLOUD_API_KEY=dotenv-llama-key\n",
        encoding="utf-8",
    )

    config = AppConfig.from_env()

    assert config.openai_api_key == "dotenv-openai-key"
