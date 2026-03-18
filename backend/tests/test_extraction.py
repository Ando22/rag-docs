from __future__ import annotations

from docsrag.extract.content import chunk_page, extract_page
from docsrag.ingestion.markdown_section_parser import parse_markdown_page


HTML = """
<html>
  <head><title>Webhook Docs</title></head>
  <body>
    <main>
      <h1>Webhooks</h1>
      <p>Verify the signature header before processing the event.</p>
      <h2>Python Example</h2>
      <p>Use the official helper to construct the event.</p>
      <pre><code class="language-python">event = stripe.Webhook.construct_event(payload, sig_header, secret)\nprint(event["id"])</code></pre>
      <p>Handle the event after verification.</p>
      <h2>Steps</h2>
      <ol>
        <li>Read the raw body.</li>
        <li>Verify the signature.</li>
      </ol>
    </main>
  </body>
</html>
"""


def test_markdown_parser_preserves_heading_hierarchy_and_code_context() -> None:
    markdown = """# Webhooks
Verify the signature header before processing the event.

## Python Example
Use the official helper to construct the event.
```python webhook verification example
event = stripe.Webhook.construct_event(payload, sig_header, secret)
print(event["id"])
```
Handle the event after verification.

## Steps
1. Read the raw body.
2. Verify the signature.
"""
    parsed = parse_markdown_page(
        source_url="https://example.com/webhooks",
        page_title="Webhook Docs",
        markdown=markdown,
    )

    python_section = parsed.sections[1]
    assert python_section.section_path == ["Webhooks", "Python Example"]
    assert python_section.code_examples[0].language == "python"
    assert python_section.code_examples[0].title == "webhook verification example"
    assert python_section.code_examples[0].preceding_text == "Use the official helper to construct the event."
    assert python_section.code_examples[0].following_text == "Handle the event after verification."
    assert parsed.sections[2].step_blocks == ["1. Read the raw body.\n2. Verify the signature."]


def test_chunk_page_creates_linked_explanation_and_code_chunks() -> None:
    page = extract_page("https://example.com/webhooks", HTML)
    chunks = chunk_page(page, docset="https://example.com")

    explanation_chunks = [chunk for chunk in chunks if chunk.chunk_type == "explanation"]
    code_chunks = [chunk for chunk in chunks if chunk.chunk_type == "code"]

    assert explanation_chunks
    assert code_chunks
    linked_explanation = next(chunk for chunk in explanation_chunks if chunk.metadata["has_code_examples"] is True)
    assert linked_explanation.metadata["linked_code_ids"]
    assert code_chunks[0].metadata["linked_explanation_ids"]
    assert code_chunks[0].code_blocks[0].title is None or isinstance(code_chunks[0].code_blocks[0].title, str)
    assert code_chunks[0].code_blocks[0].looks_like_real_example is True
