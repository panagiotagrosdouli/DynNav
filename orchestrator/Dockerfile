FROM python:3.13-slim
WORKDIR /app
COPY orchestrator /app/orchestrator
RUN mkdir /state && chown 10001:10001 /state
USER 10001:10001
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
CMD ["python","-m","orchestrator","--db","/state/queue.sqlite3","run","--root","/repo"]
