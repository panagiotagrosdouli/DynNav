FROM python:3.13-slim
WORKDIR /app
COPY . /app/orchestrator
RUN useradd --create-home --uid 10001 dynnav && mkdir /state /input && chown dynnav /state
USER dynnav
CMD ["python","-m","orchestrator.runtime","--db","/state/tasks.sqlite","--root","/input","run"]
