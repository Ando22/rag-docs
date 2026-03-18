from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from urllib.parse import urljoin

import trafilatura
from bs4 import BeautifulSoup

from docsrag.core.models import CodeBlock, DocumentChunk, PageDocument
from docsrag.ingestion.markdown_section_parser import ParsedSection, parse_markdown_page
from docsrag.pipeline.page_type import classify_page_type

HEADING_RE = re.compile("^h[1-6]$")
SECRET_PREFIX_RE = re.compile(r"^(?:sk|rk)_(?:live|test)_", re.IGNORECASE)
ERROR_TOKEN_RE = re.compile(r"^[a-z0-9_]+(?:_[a-z0-9_]+)+$", re.IGNORECASE)
CONFIG_BLOB_RE = re.compile(r"^\s*[\[{].*[\]}]\s*$", re.DOTALL)


def extract_page(url: str, html: str) -> PageDocument:
    extracted = trafilatura.extract(
        html,
        output_format="markdown",
        include_links=True,
        include_tables=False,
        include_images=False,
        favor_precision=True,
        deduplicate=True,
    )
    markdown = extracted or ""
    soup = BeautifulSoup(html, "html.parser")
    title = (soup.title.string or "").strip() if soup.title and soup.title.string else url
    text = soup.get_text("\n", strip=True)
    headings = [
        heading.get_text(" ", strip=True)
        for heading in soup.find_all(HEADING_RE)
        if heading.get_text(" ", strip=True)
    ]
    links = [anchor["href"] for anchor in soup.select("a[href]") if anchor.get("href")]
    canonical = soup.find("link", rel="canonical")
    canonical_url = urljoin(url, canonical.get("href", url)) if canonical else url
    parsed_page = parse_markdown_page(source_url=url, page_title=title, markdown=markdown)
    code_blocks = [
        _to_code_block(url=url, page_title=title, section=section, index=index)
        for section in parsed_page.sections
        for index, _ in enumerate(section.code_examples)
    ]
    content_hash = compute_page_content_hash(markdown=markdown, text=text, code_blocks=code_blocks)

    return PageDocument(
        url=url,
        canonical_url=canonical_url,
        title=title,
        markdown=markdown,
        text=text,
        code_blocks=code_blocks,
        headings=headings,
        links=links,
        metadata={
            "diagnostics": {
                "markdown_length": len(markdown),
                "text_length": len(text),
                "code_block_count": len(code_blocks),
                "parsed_section_count": len(parsed_page.sections),
                "content_hash": content_hash,
                "parsed_page": parsed_page.model_dump(mode="json"),
            }
        },
        crawled_at=datetime.now(timezone.utc),
        page_id=parsed_page.page_id,
    )


def compute_page_content_hash(markdown: str, text: str, code_blocks: list[CodeBlock]) -> str:
    payload = json.dumps(
        {
            "markdown": markdown,
            "text": text,
            "code_blocks": [block.model_dump(mode="json") for block in code_blocks],
        },
        sort_keys=True,
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def chunk_page(page: PageDocument, docset: str, max_chars: int = 1200) -> list[DocumentChunk]:
    parsed_payload = page.metadata.get("diagnostics", {}).get("parsed_page")
    parsed_page = parse_markdown_page(
        source_url=str(page.canonical_url),
        page_title=page.title,
        markdown=page.markdown,
    )
    if isinstance(parsed_payload, dict):
        from docsrag.ingestion.markdown_section_parser import ParsedPage

        parsed_page = ParsedPage(**parsed_payload)

    chunks: list[DocumentChunk] = []
    chunk_index = 0

    for section in parsed_page.sections:
        page_type = classify_page_type(
            source_url=str(page.canonical_url),
            page_title=page.title,
            section_title=section.section_title,
            headings=section.section_path,
        )
        explanation_entries = _build_explanation_entries(section, max_chars=max_chars)
        explanation_ids: list[str] = []
        linked_code_ids = [code_example.code_id for code_example in section.code_examples]

        for entry in explanation_entries:
            chunk_id = hashlib.sha1(
                f"{docset}:{page.canonical_url}:explanation:{section.section_id}:{len(explanation_ids)}:{entry}".encode()
            ).hexdigest()
            explanation_ids.append(chunk_id)
            chunks.append(
                DocumentChunk(
                    chunk_id=chunk_id,
                    docset=docset,
                    chunk_type="explanation",
                    text=entry,
                    code_blocks=[],
                    source_url=page.url,
                    canonical_url=page.canonical_url,
                    page_title=page.title,
                    section_title=section.section_title,
                    heading_breadcrumb=section.section_path,
                    chunk_index=chunk_index,
                    crawl_timestamp=page.crawled_at,
                    page_id=parsed_page.page_id,
                    section_id=section.section_id,
                    linked_chunk_ids=linked_code_ids,
                    metadata={
                        **page.metadata,
                        "page_id": parsed_page.page_id,
                        "section_id": section.section_id,
                        "section_path": section.section_path,
                        "page_type": page_type,
                        "linked_code_ids": linked_code_ids,
                        "has_code_examples": bool(linked_code_ids),
                        "chunk_role": "explanation",
                    },
                )
            )
            chunk_index += 1

        for code_example in section.code_examples:
            code_block = _to_code_block(
                url=str(page.url),
                page_title=page.title,
                section=section,
                index=section.code_examples.index(code_example),
            )
            code_metadata = _analyze_code_block(code_block)
            chunks.append(
                DocumentChunk(
                    chunk_id=hashlib.sha1(
                        f"{docset}:{page.canonical_url}:code:{section.section_id}:{code_block.code_id}".encode()
                    ).hexdigest(),
                    docset=docset,
                    chunk_type="code",
                    text=code_block.code,
                    code_blocks=[code_block],
                    source_url=page.url,
                    canonical_url=page.canonical_url,
                    page_title=page.title,
                    section_title=section.section_title,
                    heading_breadcrumb=section.section_path,
                    chunk_index=chunk_index,
                    crawl_timestamp=page.crawled_at,
                    page_id=parsed_page.page_id,
                    section_id=section.section_id,
                    linked_chunk_ids=explanation_ids,
                    metadata={
                        **page.metadata,
                        "page_id": parsed_page.page_id,
                        "section_id": section.section_id,
                        "section_path": section.section_path,
                        "page_type": page_type,
                        "linked_explanation_ids": explanation_ids,
                        "code_id": code_block.code_id,
                        "code_title": code_block.title,
                        **code_metadata,
                    },
                )
            )
            chunk_index += 1

    if not chunks:
        fallback_chunk_id = hashlib.sha1(f"{docset}:{page.canonical_url}:fallback".encode()).hexdigest()
        chunks.append(
            DocumentChunk(
                chunk_id=fallback_chunk_id,
                docset=docset,
                chunk_type="explanation",
                text=page.text[:max_chars],
                code_blocks=[],
                source_url=page.url,
                canonical_url=page.canonical_url,
                page_title=page.title,
                section_title=page.title,
                heading_breadcrumb=[page.title],
                chunk_index=0,
                crawl_timestamp=page.crawled_at,
                page_id=parsed_page.page_id,
                section_id=None,
                linked_chunk_ids=[],
                metadata={
                    **page.metadata,
                    "page_id": parsed_page.page_id,
                    "section_path": [page.title],
                    "page_type": classify_page_type(
                        source_url=str(page.canonical_url),
                        page_title=page.title,
                        section_title=page.title,
                        headings=page.headings,
                    ),
                    "linked_code_ids": [],
                    "has_code_examples": False,
                    "chunk_role": "explanation",
                },
            )
        )

    return chunks


def _build_explanation_entries(section: ParsedSection, *, max_chars: int) -> list[str]:
    entries: list[str] = []
    current_parts: list[str] = []

    def flush() -> None:
        if current_parts:
            entries.append("\n\n".join(current_parts).strip())
            current_parts.clear()

    for paragraph in section.explanation_blocks:
        candidate = "\n\n".join(current_parts + [paragraph]).strip()
        if current_parts and len(candidate) > max_chars:
            flush()
        current_parts.append(paragraph)

    for steps in section.step_blocks:
        candidate = "\n\n".join(current_parts + [steps]).strip()
        if current_parts and len(candidate) > max_chars:
            flush()
        current_parts.append(steps)

    flush()
    return [entry for entry in entries if entry.strip()]


def _to_code_block(url: str, page_title: str, section: ParsedSection, index: int) -> CodeBlock:
    example = section.code_examples[index]
    metadata = _analyze_code_block_text(example.code)
    return CodeBlock(
        language=(example.language or "text").lower(),
        code=example.code,
        source_url=url,
        page_title=page_title,
        section_title=section.section_title,
        code_id=example.code_id,
        title=example.title,
        preceding_text=example.preceding_text,
        following_text=example.following_text,
        code_length=metadata["code_length"],
        line_count=metadata["line_count"],
        looks_like_real_example=metadata["looks_like_real_example"],
        looks_like_config_blob=metadata["looks_like_config_blob"],
        usefulness_score=metadata["usefulness_score"],
    )


def _analyze_code_block(block: CodeBlock) -> dict[str, object]:
    return _analyze_code_block_text(block.code)


def _analyze_code_block_text(code: str) -> dict[str, object]:
    stripped = code.strip()
    lines = [line for line in stripped.splitlines() if line.strip()]
    code_length = len(stripped)
    line_count = len(lines)
    token_count = len(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", stripped))
    looks_like_config_blob = bool(CONFIG_BLOB_RE.match(stripped)) and line_count > 8
    looks_like_secret_prefix = bool(SECRET_PREFIX_RE.match(stripped))
    looks_like_error_token = bool(ERROR_TOKEN_RE.match(stripped)) and line_count == 1 and token_count <= 4
    looks_like_real_example = (
        line_count >= 2
        or any(marker in stripped for marker in ("(", ")", "{", "}", "import ", "const ", "def ", "curl "))
    ) and not looks_like_secret_prefix and not looks_like_error_token
    usefulness = 0.0
    if code_length >= 24:
        usefulness += 0.3
    if line_count >= 2:
        usefulness += 0.2
    if looks_like_real_example:
        usefulness += 0.35
    if looks_like_config_blob:
        usefulness -= 0.2
    if looks_like_secret_prefix or looks_like_error_token:
        usefulness -= 0.5
    usefulness = max(0.0, min(round(usefulness, 3), 1.0))
    return {
        "code_length": code_length,
        "line_count": line_count,
        "looks_like_real_example": looks_like_real_example,
        "looks_like_config_blob": looks_like_config_blob,
        "usefulness_score": usefulness,
    }
