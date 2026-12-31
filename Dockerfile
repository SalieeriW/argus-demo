FROM ghcr.io/astral-sh/uv:0.13.5@sha256:32a7bb39b496babbd997b0a39a4d66c126bdaf5661b302bf6f06abda8deca6ff AS uv
FROM python:3.14-slim-trixie@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0 AS build
COPY --from=uv /uv /usr/local/bin/uv
COPY requirements.txt /build/requirements.txt
RUN uv venv /opt/eta && uv pip sync --no-cache --python /opt/eta/bin/python /build/requirements.txt
FROM python:3.14-slim-trixie@sha256:6d1ef73b35eb9aa9e2e268517bc82e2e8ec7a74dbac397b46c70b020331084d0
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PATH="/opt/eta/bin:$PATH"
COPY --from=build /opt/eta /opt/eta
WORKDIR /srv
COPY --chmod=444 api.py estimate.py telemetry.py ./
ARG REVISION
RUN echo "$REVISION" | grep -Ex '[0-9a-f]{40}' > revision
LABEL org.opencontainers.image.revision=$REVISION
USER 10001:10001
EXPOSE 8000
ENTRYPOINT ["gunicorn","api:serve","--bind=0.0.0.0:8000","--worker-class=gthread"]
