FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/* \
    && useradd --uid 10001 --create-home dynnav && mkdir -p /app /state && chown dynnav:dynnav /state
WORKDIR /app
COPY *.py agents.json /app/
USER 10001
ENTRYPOINT ["python", "/app/runtime.py", "--db", "/state/state.db"]
CMD ["run", "--repo", "/source", "--workspaces", "/state/workspaces"]
