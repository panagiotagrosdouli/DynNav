FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --create-home dynnav
WORKDIR /app
COPY orchestrator /app/orchestrator
USER 10001:10001
ENV PYTHONDONTWRITEBYTECODE=1
ENTRYPOINT ["python","-m","orchestrator.cli","--db","/state/queue.db"]
CMD ["run","--root","/state/workspaces"]
