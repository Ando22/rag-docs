from __future__ import annotations

from urllib.parse import urljoin
from xml.etree import ElementTree

import httpx


def discover_sitemap_urls(root_url: str, client: httpx.Client) -> list[str]:
    sitemap_url = urljoin(root_url, "/sitemap.xml")
    try:
        response = client.get(sitemap_url, follow_redirects=True)
        response.raise_for_status()
    except httpx.HTTPError:
        return []

    try:
        root = ElementTree.fromstring(response.text)
    except ElementTree.ParseError:
        return []

    urls: list[str] = []
    for loc in root.findall(".//{*}loc"):
        if loc.text:
            urls.append(loc.text.strip())
    return urls

