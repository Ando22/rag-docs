from __future__ import annotations

from pathlib import Path

import typer
import uvicorn
from dotenv import set_key

from docsrag.config.settings import get_settings
from docsrag.dependencies import get_db_engine
from docsrag.dependencies import get_docs_service, get_ingest_service, get_status_service
from docsrag.db.session import init_db

app = typer.Typer(help="docsrag command line interface")
config_app = typer.Typer(help="Configuration commands")
app.add_typer(config_app, name="config")


@app.command()
def ingest(url: str) -> None:
    result = get_ingest_service().ingest(url)
    typer.echo(
        f"Ingested {result.pages_crawled} pages and indexed {result.chunks_indexed} chunks from {result.root_url}"
    )


@app.command()
def ask(
    question: str,
    docset: str = typer.Option(..., help="Indexed docset root URL to search"),
    mode: str = typer.Option("explain"),
    language: str | None = typer.Option(None),
    strict_mode: bool = typer.Option(False),
    top_k: int | None = typer.Option(None, min=1, max=20),
) -> None:
    response = get_docs_service().ask_docs(
        docset=docset,
        question=question,
        mode=mode,  # type: ignore[arg-type]
        language=language,
        top_k=top_k,
        strict_mode=strict_mode,
    )
    typer.echo(response.answer)
    for step in response.implementation_steps:
        typer.echo(f"- {step}")
    for index, citation in enumerate(response.citations, start=1):
        typer.echo(f"[{index}] {citation.page_title} - {citation.url}")


@app.command()
def chat(docset: str = typer.Option(..., help="Indexed docset root URL to search")) -> None:
    typer.echo("Interactive docsrag chat. Type 'exit' to quit.")
    while True:
        question = typer.prompt("Question")
        if question.strip().lower() in {"exit", "quit"}:
            break
        response = get_docs_service().ask_docs(docset=docset, question=question)
        typer.echo(response.answer)
        for index, citation in enumerate(response.citations, start=1):
            typer.echo(f"[{index}] {citation.page_title} - {citation.url}")


@app.command()
def serve(
    host: str = typer.Option(None),
    port: int = typer.Option(None),
    reload: bool = typer.Option(False, help="Enable auto-reload for development"),
) -> None:
    settings = get_settings()
    init_db(get_db_engine())
    uvicorn.run(
        "docsrag.main:app",
        host=host or settings.api_host,
        port=port or settings.api_port,
        reload=reload or settings.app_env == "development",
    )


@app.command()
def migrate() -> None:
    init_db(get_db_engine())
    typer.echo("Database migration/bootstrap completed.")


@app.command()
def status() -> None:
    current = get_status_service().get_status()
    typer.echo(f"Indexed documents: {current.indexed_documents}")
    typer.echo(f"Indexed chunks: {current.indexed_chunks}")
    typer.echo(f"Embedding model: {current.embedding_model}")
    typer.echo(f"LLM model: {current.llm_model}")


@app.command()
def reset() -> None:
    get_status_service().reset()
    typer.echo("Local crawl artifacts and vector store cleared.")


@config_app.command("init")
def config_init(path: str | None = None) -> None:
    repo_root = Path(__file__).resolve().parents[2]
    target_path = repo_root / ".env" if path is None else Path(path)
    env_path = target_path
    if not env_path.exists():
        env_path.write_text("", encoding="utf-8")
    settings = get_settings()
    defaults = {
        "OPENAI_API_KEY": settings.openai_api_key,
        "DOCSRAG_LLM_PROVIDER": settings.llm_provider,
        "DOCSRAG_LLM_MODEL": settings.openai_llm_model,
        "DOCSRAG_EMBEDDING_PROVIDER": settings.embedding_provider,
        "DOCSRAG_EMBEDDING_MODEL": settings.openai_embedding_model,
        "DOCSRAG_API_URL": settings.api_url,
        "NEXT_PUBLIC_API_URL": settings.api_url,
        "DOCSRAG_API_HOST": settings.api_host,
        "DOCSRAG_API_PORT": str(settings.api_port),
    }
    for key, value in defaults.items():
        set_key(str(env_path), key, value)
    typer.echo(f"Wrote defaults to {env_path}")


if __name__ == "__main__":
    app()
