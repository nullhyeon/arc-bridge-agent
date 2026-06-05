from __future__ import annotations

import argparse
from pathlib import Path
from typing import Sequence

from arc_bridge_agent.config import AppConfig
from arc_bridge_agent.persistence.database import (
    DEFAULT_DATABASE_URL,
    create_database_engine,
    create_session_factory,
    initialize_database,
)
from arc_bridge_agent.persistence.repositories import ArcBridgeRepository
from arc_bridge_agent.policy_rag import (
    DEFAULT_SCORE_THRESHOLD,
    DEFAULT_TOP_K,
    OpenAIEmbeddingClient,
    PolicyIngestionService,
    PolicyRetriever,
)


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    repository = _repository(args.database_url)

    if args.command == "ingest":
        config = AppConfig.from_env()
        documents = PolicyIngestionService(
            repository=repository,
            embedding_client=OpenAIEmbeddingClient(config),
        ).ingest_directory(Path(args.path))
        chunks = repository.list_policy_chunks()
        print(f"ingested={len(documents)} chunks={len(chunks)}")
        for document in documents:
            print(f"{document.policy_id}\t{document.source_type}\t{document.version}")
        return 0

    if args.command == "list":
        documents = repository.list_policy_documents()
        for document in documents:
            chunk_count = len(repository.list_policy_chunks(document.policy_id))
            print(
                f"{document.policy_id}\t{document.source_type}\t"
                f"{document.version}\tchunks={chunk_count}"
            )
        print(f"documents={len(documents)}")
        return 0

    if args.command == "search":
        config = AppConfig.from_env()
        query = " ".join(args.query)
        result = PolicyRetriever(
            repository=repository,
            embedding_client=OpenAIEmbeddingClient(config),
        ).retrieve(
            case_id=args.case_id,
            query=query,
            top_k=args.top_k,
            score_threshold=args.score_threshold,
        )
        print(f"retrieval_id={result.retrieval_id} results={len(result.retrieved_policy_refs)}")
        for ref in result.retrieved_policy_refs:
            print(f"{ref.relevance_score:.4f}\t{ref.policy_id}\t{ref.section}")
        return 0

    parser.error("unknown command")
    return 2


def _repository(database_url: str) -> ArcBridgeRepository:
    engine = create_database_engine(database_url)
    initialize_database(engine)
    return ArcBridgeRepository(create_session_factory(engine))


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m arc_bridge_agent.policy")
    parser.add_argument("--database-url", default=DEFAULT_DATABASE_URL)
    subparsers = parser.add_subparsers(dest="command", required=True)

    ingest = subparsers.add_parser("ingest")
    ingest.add_argument("path")

    subparsers.add_parser("list")

    search = subparsers.add_parser("search")
    search.add_argument("query", nargs="+")
    search.add_argument("--case-id", default="policy-cli-search")
    search.add_argument("--top-k", type=int, default=DEFAULT_TOP_K)
    search.add_argument("--score-threshold", type=float, default=DEFAULT_SCORE_THRESHOLD)
    return parser


if __name__ == "__main__":
    raise SystemExit(main())
