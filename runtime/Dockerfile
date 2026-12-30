FROM ghcr.io/astral-sh/uv:0.13.5@sha256:32a7bb39b496babbd997b0a39a4d66c126bdaf5661b302bf6f06abda8deca6ff AS uv
FROM python:3.14-slim-trixie@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0 AS dependencies
WORKDIR /srv
COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache --no-python-downloads

FROM python:3.14-slim-trixie@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/srv/.venv/bin:$PATH"
COPY --from=dependencies /srv/.venv /srv/.venv
WORKDIR /srv
COPY --chmod=444 http_service.py api.py estimate.py identity.json ./
ARG REVISION
LABEL org.opencontainers.image.revision=$REVISION
USER 10001:10001
RUN python -c "import http_service"
EXPOSE 8000
ENTRYPOINT ["gunicorn", "http_service:app", "--bind=0.0.0.0:8000", "--worker-class=gthread"]
