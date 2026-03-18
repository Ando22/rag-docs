from __future__ import annotations

import json
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection
from chromadb.config import Settings as ChromaSettings
from docsrag.config.settings import Settings
from docsrag.core.models import CodeBlock, DocumentChunk


class ChromaRepository:
    def __init__(self, settings: Settings) -> None:
        self._client = chromadb.PersistentClient(
            path=str(settings.chroma_persist_directory),
            settings=ChromaSettings(anonymized_telemetry=False),
        )
        self._collection: Collection = self._client.get_or_create_collection(name="docsrag_chunks")

    def upsert_chunks(self, chunks: list[DocumentChunk], embeddings: list[list[float]]) -> None:
        if not chunks:
            return
        self._collection.upsert(
            ids=[chunk.chunk_id for chunk in chunks],
            documents=[chunk.text for chunk in chunks],
            embeddings=embeddings,
            metadatas=[self._chunk_metadata(chunk) for chunk in chunks],
        )

    def query(
        self,
        embedding: list[float],
        top_k: int,
        docset: str | None = None,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        filters = where or {}
        if docset:
            filters = {"$and": ([{"docset": docset}] + ([filters] if filters else []))}
        results = self._collection.query(
            query_embeddings=[embedding],
            n_results=max(top_k, 1),
            include=["documents", "metadatas", "distances"],
            where=filters or None,
        )
        matches: list[dict[str, Any]] = []
        ids = results.get("ids", [[]])[0]
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        for chunk_id, document, metadata, distance in zip(
            ids, documents, metadatas, distances, strict=False
        ):
            matches.append(
                {
                    "chunk_id": chunk_id,
                    "text": document,
                    "metadata": metadata,
                    "distance": distance,
                }
            )
        return matches

    def get(
        self,
        *,
        docset: str | None = None,
        where: dict[str, Any] | None = None,
        limit: int | None = None,
    ) -> list[dict[str, Any]]:
        filters = where or {}
        if docset:
            filters = {"$and": ([{"docset": docset}] + ([filters] if filters else []))}
        results = self._collection.get(where=filters or None, limit=limit, include=["documents", "metadatas"])
        matches: list[dict[str, Any]] = []
        ids = results.get("ids", [])
        documents = results.get("documents", [])
        metadatas = results.get("metadatas", [])
        for chunk_id, document, metadata in zip(ids, documents, metadatas, strict=False):
            matches.append(
                {
                    "chunk_id": chunk_id,
                    "text": document,
                    "metadata": metadata,
                }
            )
        return matches

    def reset(self) -> None:
        self._client.delete_collection(name="docsrag_chunks")
        self._collection = self._client.get_or_create_collection(name="docsrag_chunks")

    def delete_page_chunks(self, docset: str, canonical_url: str) -> None:
        print(f"Deleting chunks for {canonical_url} in {docset}")
        self._collection.delete(
            where={
                "$and": [
                    {"docset": docset},
                    {"canonical_url": canonical_url},
                ]
            }
        )

    def count(self, docset: str | None = None) -> int:
        if not docset:
            return self._collection.count()
        results = self._collection.get(where={"docset": docset}, include=[])
        return len(results.get("ids", []))

    @staticmethod
    def _chunk_metadata(chunk: DocumentChunk) -> dict[str, Any]:
        return {
            "docset": chunk.docset,
            "chunk_type": chunk.chunk_type,
            "source_url": str(chunk.source_url),
            "canonical_url": str(chunk.canonical_url),
            "page_title": chunk.page_title,
            "section_title": chunk.section_title,
            "heading_breadcrumb": " > ".join(chunk.heading_breadcrumb),
            "chunk_index": chunk.chunk_index,
            "crawl_timestamp": chunk.crawl_timestamp.isoformat(),
            "has_code_blocks": bool(chunk.code_blocks),
            "code_block_count": len(chunk.code_blocks),
            "code_language": chunk.code_blocks[0].language if chunk.code_blocks else "",
            "page_type": str(chunk.metadata.get("page_type", "unknown")),
            "page_id": chunk.page_id or "",
            "section_id": chunk.section_id or "",
            "section_path": " > ".join(chunk.metadata.get("section_path", chunk.heading_breadcrumb)),
            "linked_chunk_ids": json.dumps(chunk.linked_chunk_ids),
            "linked_code_ids": json.dumps(chunk.metadata.get("linked_code_ids", [])),
            "linked_explanation_ids": json.dumps(chunk.metadata.get("linked_explanation_ids", [])),
            "has_code_examples": bool(chunk.metadata.get("has_code_examples", False)),
            "code_id": str(chunk.metadata.get("code_id", "")),
            "code_title": str(chunk.metadata.get("code_title", "")),
            "code_length": int(chunk.metadata.get("code_length", chunk.code_blocks[0].code_length if chunk.code_blocks and chunk.code_blocks[0].code_length is not None else 0)),
            "line_count": int(chunk.metadata.get("line_count", chunk.code_blocks[0].line_count if chunk.code_blocks and chunk.code_blocks[0].line_count is not None else 0)),
            "looks_like_real_example": bool(chunk.metadata.get("looks_like_real_example", chunk.code_blocks[0].looks_like_real_example if chunk.code_blocks else False)),
            "looks_like_config_blob": bool(chunk.metadata.get("looks_like_config_blob", chunk.code_blocks[0].looks_like_config_blob if chunk.code_blocks else False)),
            "usefulness_score": float(chunk.metadata.get("usefulness_score", chunk.code_blocks[0].usefulness_score if chunk.code_blocks and chunk.code_blocks[0].usefulness_score is not None else 0.0)),
            "code_blocks_json": json.dumps(
                [block.model_dump(mode="json") for block in chunk.code_blocks]
            ),
        }

    @staticmethod
    def hydrate_code_blocks(metadata: dict[str, Any]) -> list[CodeBlock]:
        raw = metadata.get("code_blocks_json", "[]")
        try:
            return [CodeBlock(**item) for item in json.loads(raw)]
        except (TypeError, json.JSONDecodeError):
            return []
