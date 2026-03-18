from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import quote_plus, unquote_plus

from docsrag.config.settings import Settings
from docsrag.core.models import PageDocument


class CrawlStorageRepository:
    def __init__(self, settings: Settings) -> None:
        self._directory = Path(settings.data_directory) / "crawls"
        self._directory.mkdir(parents=True, exist_ok=True)

    def save_pages(self, root_url: str, pages: list[PageDocument]) -> None:
        path = self._directory / f"{quote_plus(root_url)}.json"
        payload = {
            "docset": root_url,
            "pages": [page.model_dump(mode="json") for page in pages],
        }
        path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def latest_sources(self, limit: int = 5) -> list[str]:
        files = sorted(self._directory.glob("*.json"), key=lambda item: item.stat().st_mtime, reverse=True)
        return [unquote_plus(file.stem) for file in files[:limit]]

    def get_page(self, docset: str, url: str) -> PageDocument | None:
        path = self._directory / f"{quote_plus(docset)}.json"
        if not path.exists():
            return None
        payload = json.loads(path.read_text(encoding="utf-8"))
        for item in payload.get("pages", []):
            if item["url"] == url or item["canonical_url"] == url:
                return PageDocument(**item)
        return None

    def reset(self) -> None:
        for file in self._directory.glob("*.json"):
            file.unlink()
