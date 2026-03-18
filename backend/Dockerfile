FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    POETRY_VERSION=1.8.4

WORKDIR /app

RUN pip install "poetry==$POETRY_VERSION"

COPY pyproject.toml poetry.lock* /app/
RUN poetry config virtualenvs.create false && poetry install --no-interaction --no-root

COPY . /app
RUN poetry install --no-interaction

EXPOSE 8000

CMD ["sh", "-lc", "poetry run docsrag migrate && poetry run docsrag serve --host 0.0.0.0 --port 8000"]
