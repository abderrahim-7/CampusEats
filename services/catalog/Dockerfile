FROM python:3.12-slim

WORKDIR /srv
COPY pyproject.toml .
COPY app app
RUN pip install --no-cache-dir .

# Port of the catalog service (see CLAUDE.md).
ENV PORT=8002
EXPOSE 8002
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
