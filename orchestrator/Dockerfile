FROM python:3.13-slim
ARG WORKER_UID=10001
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/* \
 && useradd --uid "$WORKER_UID" --create-home worker && mkdir -p /state /work && chown worker:worker /state /work
ENV PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY orchestrator /app/orchestrator
USER worker
ENTRYPOINT ["python","-m","orchestrator"]
CMD ["--db","/state/orchestrator.sqlite3","run","--root","/inputs","--workspace","/work"]
