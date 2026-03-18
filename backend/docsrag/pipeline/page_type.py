from __future__ import annotations

import re

PAGE_TYPES = {
    "how_to",
    "guide",
    "reference",
    "api_reference",
    "error_reference",
    "best_practices",
    "security",
    "overview",
    "changelog",
    "faq",
    "unknown",
}


def classify_page_type(
    *,
    source_url: str,
    page_title: str | None,
    section_title: str | None,
    headings: list[str] | None = None,
) -> str:
    url = source_url.lower()
    title = (page_title or "").lower()
    section = (section_title or "").lower()
    heading_text = " ".join(headings or []).lower()
    haystack = " ".join(part for part in [title, section, heading_text] if part)

    if any(token in url for token in ("/errors", "/error", "/troubleshooting")) or "error" in haystack:
        return "error_reference"
    if any(token in url for token in ("/api/", "/reference", "/sdk")) or re.search(r"\bapi reference\b", haystack):
        return "api_reference"
    if any(token in haystack for token in ("best practices", "best practice")):
        return "best_practices"
    if any(token in haystack for token in ("security", "secure", "protect", "secret key")):
        return "security"
    if any(token in haystack for token in ("how to", "getting started", "quickstart", "walkthrough")):
        return "how_to"
    if "guide" in haystack:
        return "guide"
    if any(token in haystack for token in ("overview", "introduction", "concepts")):
        return "overview"
    if "changelog" in haystack or "/changelog" in url or "/release-notes" in url:
        return "changelog"
    if "faq" in haystack or "/faq" in url:
        return "faq"
    if any(token in haystack for token in ("reference", "parameters", "attributes")):
        return "reference"
    return "unknown"
