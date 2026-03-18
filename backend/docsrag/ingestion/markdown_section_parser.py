from __future__ import annotations

import hashlib
import re
from typing import Literal

from pydantic import BaseModel, Field


HEADING_RE = re.compile(r"^(?P<level>#{1,6})\s+(?P<title>.+?)\s*$")
ORDERED_LIST_RE = re.compile(r"^\s*\d+[.)]\s+")
UNORDERED_LIST_RE = re.compile(r"^\s*[-*+]\s+")
FENCE_RE = re.compile(r"^(?P<fence>`{3,}|~{3,})(?P<info>.*)$")


class CodeExampleBlock(BaseModel):
    code_id: str
    language: str | None = None
    title: str | None = None
    code: str
    preceding_text: str | None = None
    following_text: str | None = None


class ParsedSection(BaseModel):
    section_id: str
    page_title: str
    section_title: str
    section_path: list[str] = Field(default_factory=list)
    explanation_blocks: list[str] = Field(default_factory=list)
    step_blocks: list[str] = Field(default_factory=list)
    code_examples: list[CodeExampleBlock] = Field(default_factory=list)


class ParsedPage(BaseModel):
    page_id: str
    source_url: str
    page_title: str
    sections: list[ParsedSection] = Field(default_factory=list)


class _Block(BaseModel):
    kind: Literal["paragraph", "list", "code"]
    text: str
    language: str | None = None
    title: str | None = None


def parse_markdown_page(*, source_url: str, page_title: str, markdown: str) -> ParsedPage:
    normalized_title = page_title.strip() or source_url
    page_id = hashlib.sha1(f"{source_url}:{normalized_title}".encode("utf-8")).hexdigest()
    lines = markdown.splitlines()
    sections: list[ParsedSection] = []
    heading_stack: list[tuple[int, str]] = []
    current_title = normalized_title
    current_path = [normalized_title]
    current_blocks: list[_Block] = []
    saw_heading = False

    def flush_section() -> None:
        nonlocal current_blocks
        if not current_blocks and not saw_heading:
            return
        sections.append(
            _build_section(
                page_id=page_id,
                page_title=normalized_title,
                section_title=current_title,
                section_path=list(current_path),
                blocks=current_blocks,
            )
        )
        current_blocks = []

    index = 0
    while index < len(lines):
        line = lines[index]
        heading_match = HEADING_RE.match(line)
        if heading_match:
            flush_section()
            saw_heading = True
            level = len(heading_match.group("level"))
            heading = heading_match.group("title").strip()
            heading_stack[:] = [item for item in heading_stack if item[0] < level]
            heading_stack.append((level, heading))
            current_title = heading
            current_path = [item[1] for item in heading_stack]
            index += 1
            continue

        fence_match = FENCE_RE.match(line)
        if fence_match:
            fence = fence_match.group("fence")
            info = fence_match.group("info").strip()
            language, title = _parse_fence_info(info)
            code_lines: list[str] = []
            index += 1
            while index < len(lines) and not lines[index].startswith(fence):
                code_lines.append(lines[index])
                index += 1
            current_blocks.append(
                _Block(
                    kind="code",
                    text="\n".join(code_lines).strip("\n"),
                    language=language,
                    title=title,
                )
            )
            index += 1
            continue

        if not line.strip():
            index += 1
            continue

        if _is_list_line(line):
            list_lines = [line.strip()]
            index += 1
            while index < len(lines) and lines[index].strip() and _is_list_line(lines[index]):
                list_lines.append(lines[index].strip())
                index += 1
            current_blocks.append(_Block(kind="list", text="\n".join(list_lines)))
            continue

        paragraph_lines = [line.strip()]
        index += 1
        while index < len(lines):
            candidate = lines[index]
            if not candidate.strip() or HEADING_RE.match(candidate) or FENCE_RE.match(candidate) or _is_list_line(candidate):
                break
            paragraph_lines.append(candidate.strip())
            index += 1
        current_blocks.append(_Block(kind="paragraph", text="\n".join(paragraph_lines)))

    flush_section()

    if not sections:
        sections.append(
            ParsedSection(
                section_id=hashlib.sha1(f"{page_id}:root".encode("utf-8")).hexdigest(),
                page_title=normalized_title,
                section_title=normalized_title,
                section_path=[normalized_title],
                explanation_blocks=[markdown.strip()] if markdown.strip() else [],
            )
        )

    return ParsedPage(page_id=page_id, source_url=source_url, page_title=normalized_title, sections=sections)


def _build_section(
    *,
    page_id: str,
    page_title: str,
    section_title: str,
    section_path: list[str],
    blocks: list[_Block],
) -> ParsedSection:
    section_id = hashlib.sha1(f"{page_id}:{' > '.join(section_path)}".encode("utf-8")).hexdigest()
    explanation_blocks: list[str] = []
    step_blocks: list[str] = []
    code_examples: list[CodeExampleBlock] = []

    for index, block in enumerate(blocks):
        if block.kind == "paragraph":
            explanation_blocks.append(block.text)
            continue
        if block.kind == "list":
            step_blocks.append(block.text)
            continue
        if block.kind != "code" or not block.text.strip():
            continue
        previous = _nearest_text(blocks, index=index, direction=-1)
        following = _nearest_text(blocks, index=index, direction=1)
        code_examples.append(
            CodeExampleBlock(
                code_id=hashlib.sha1(f"{section_id}:code:{len(code_examples)}:{block.text}".encode("utf-8")).hexdigest(),
                language=block.language,
                title=block.title,
                code=block.text,
                preceding_text=previous,
                following_text=following,
            )
        )

    return ParsedSection(
        section_id=section_id,
        page_title=page_title,
        section_title=section_title,
        section_path=section_path,
        explanation_blocks=explanation_blocks,
        step_blocks=step_blocks,
        code_examples=code_examples,
    )


def _nearest_text(blocks: list[_Block], *, index: int, direction: int) -> str | None:
    cursor = index + direction
    while 0 <= cursor < len(blocks):
        block = blocks[cursor]
        if block.kind in {"paragraph", "list"} and block.text.strip():
            return block.text.strip()
        cursor += direction
    return None


def _parse_fence_info(info: str) -> tuple[str | None, str | None]:
    if not info:
        return None, None
    parts = [part for part in re.split(r"\s+", info) if part]
    if not parts:
        return None, None
    language = parts[0].strip("{}").lower() or None
    title = " ".join(parts[1:]).strip() or None
    if title and title[0] in {'"', "'"} and title[-1] == title[0]:
        title = title[1:-1]
    return language, title


def _is_list_line(line: str) -> bool:
    return bool(ORDERED_LIST_RE.match(line) or UNORDERED_LIST_RE.match(line))
