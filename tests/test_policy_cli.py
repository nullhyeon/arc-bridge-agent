from __future__ import annotations

from pathlib import Path

from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.policy_rag import OpenAIEmbeddingClient


class FakeEmbeddingClient:
    model = "fake-embedding"

    def embed(self, text: str) -> list[float]:
        lowered = text.lower()
        return [
            1.0 if "student" in lowered else 0.0,
            1.0 if "name" in lowered else 0.0,
            1.0 if "mismatch" in lowered else 0.0,
            1.0 if "residence" in lowered else 0.0,
        ]


def test_policy_cli_ingest_list_and_search(tmp_path: Path, monkeypatch, capsys):
    from arc_bridge_agent import policy

    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_MODEL", "test-model")
    monkeypatch.setenv("LLAMA_CLOUD_API_KEY", "test-llama-key")
    monkeypatch.setattr(
        policy,
        "OpenAIEmbeddingClient",
        lambda config: FakeEmbeddingClient(),
    )
    database_url = f"sqlite:///{tmp_path / 'policy-cli.sqlite3'}"

    assert policy.main(["--database-url", database_url, "ingest", "policy_corpus"]) == 0
    ingest_output = capsys.readouterr().out
    assert "ingested=6" in ingest_output

    assert policy.main(["--database-url", database_url, "list"]) == 0
    list_output = capsys.readouterr().out
    assert "limited_account_opening_policy" in list_output
    assert "document_mismatch_review_policy" in list_output

    assert (
        policy.main(
            [
                "--database-url",
                database_url,
                "search",
                "student name mismatch admission letter passport",
            ]
        )
        == 0
    )
    search_output = capsys.readouterr().out
    assert "document_mismatch_review_policy" in search_output


def test_openai_embedding_client_uses_default_model(monkeypatch):
    monkeypatch.delenv("OPENAI_EMBEDDING_MODEL", raising=False)
    captured = {}

    class FakeEmbeddings:
        def create(self, *, model, input):
            captured["model"] = model
            captured["input"] = input

            class Response:
                data = [type("Embedding", (), {"embedding": [0.1, 0.2]})()]

            return Response()

    class FakeOpenAI:
        def __init__(self, *, api_key, timeout):
            self.embeddings = FakeEmbeddings()

    monkeypatch.setattr("arc_bridge_agent.policy_rag.OpenAI", FakeOpenAI)
    client = OpenAIEmbeddingClient(
        AppConfig(
            openai_api_key="test-key",
            openai_model="test-model",
            llama_cloud_api_key="test-llama-key",
        )
    )

    assert client.embed("hello") == [0.1, 0.2]
    assert captured["model"] == "text-embedding-3-small"
