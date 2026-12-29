
FROM python:3.12-slim

WORKDIR /srv

COPY pyproject.toml .
COPY app app

RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir --index-url https://pypi.org/simple .

ENV PORT=8002

EXPOSE 8002

CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
