FROM python:3.13-slim
WORKDIR /app
COPY orchestrator /app/orchestrator
RUN mkdir /data && chown 10001:10001 /data
USER 10001:10001
ENV PYTHONDONTWRITEBYTECODE=1
CMD ["python","-m","orchestrator.runtime","--db","/data/state.db","--workspace","/data/workspaces","run","--workers","2"]
