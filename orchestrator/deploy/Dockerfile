FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends git util-linux && rm -rf /var/lib/apt/lists/* && useradd --uid 10001 --create-home dynnav
WORKDIR /app
COPY orchestrator /app/orchestrator
USER dynnav
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENTRYPOINT ["python","-m","orchestrator.runtime"]
