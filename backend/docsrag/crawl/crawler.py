from __future__ import annotations

from collections import deque
from urllib.parse import urljoin, urlparse, urlunparse

import httpx

from docsrag.config.settings import Settings
from docsrag.core.models import CrawlStats, PageDocument
from docsrag.crawl.robots import RobotsPolicy
from docsrag.crawl.sitemap import discover_sitemap_urls
from docsrag.extract.content import extract_page


def normalize_url(url: str) -> str:
    parsed = urlparse(url)
    cleaned = parsed._replace(fragment="", query="")
    path = cleaned.path or "/"
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    return urlunparse((cleaned.scheme, cleaned.netloc, path, "", "", ""))


class DocumentationCrawler:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.robots = RobotsPolicy()

    def crawl(self, root_url: str) -> tuple[list[PageDocument], CrawlStats]:
        root_url = normalize_url(root_url)
        root = urlparse(root_url)
        stats = CrawlStats()
        visited: set[str] = set()
        queue: deque[str] = deque([root_url])
        documents: list[PageDocument] = []

        with httpx.Client(
            timeout=self.settings.crawl_timeout_seconds,
            headers={"User-Agent": "docsrag/0.1"},
        ) as client:
            for sitemap_url in discover_sitemap_urls(root_url, client):
                queue.append(normalize_url(sitemap_url))

            while queue and stats.crawled < self.settings.crawl_max_pages:
                current = normalize_url(queue.popleft())
                if current in visited:
                    stats.skipped += 1
                    continue

                visited.add(current)
                stats.discovered = len(visited) + len(queue)

                parsed = urlparse(current)
                if parsed.netloc != root.netloc:
                    stats.skipped += 1
                    continue
                if not self.robots.allowed(current, client):
                    stats.skipped += 1
                    continue

                try:
                    html = self._fetch_html(current, client)
                except httpx.HTTPError:
                    stats.skipped += 1
                    continue

                page = extract_page(current, html)
                documents.append(page)
                stats.crawled += 1

                for href in page.links:
                    absolute = normalize_url(urljoin(current, href))
                    absolute_parsed = urlparse(absolute)
                    if absolute_parsed.netloc == root.netloc and absolute not in visited:
                        queue.append(absolute)

        return documents, stats

    def _fetch_html(self, url: str, client: httpx.Client) -> str:
        if self.settings.use_playwright:
            try:
                from playwright.sync_api import sync_playwright

                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(headless=True)
                    page = browser.new_page()
                    page.goto(url, wait_until="networkidle", timeout=self.settings.crawl_timeout_seconds * 1000)
                    html = page.content()
                    browser.close()
                    return html
            except Exception:
                pass

        response = client.get(url, follow_redirects=True)
        response.raise_for_status()
        content_type = response.headers.get("content-type", "")
        if "text/html" not in content_type:
            raise httpx.HTTPError(f"Unsupported content type for {url}: {content_type}")
        return response.text
