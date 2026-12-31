# Researcher API deployment

The Next.js researcher workspace is a static export. It needs a separately running
FastAPI service for protocol compilation, experiment execution, event streaming,
and artifact downloads.

## Deploy the API

The repository includes `Dockerfile.researcher` and a Render Blueprint in
`render.yaml`. Create a Render Web Service from this repository and use the
Blueprint. The service exposes `/health` and listens on the platform-provided
`PORT` through the standard Docker web-service contract.

For another container host, run:

```bash
docker build -f Dockerfile.researcher -t dynnav-researcher-api .
docker run --rm -p 8000:8000 \
  -e DYNNAV_CORS_ORIGINS=https://dyn-nav.vercel.app \
  dynnav-researcher-api
```

## Connect the static workspace

Set `NEXT_PUBLIC_DYNNAV_API_URL` in the Vercel project that builds `apps/web`
to the deployed API origin, for example `https://dynnav-researcher-api.example.com`.
It must be an origin only: do not include a path, credentials, query string, or
fragment. Redeploy the static workspace after changing the variable.

Verify both sides before calling the deployment complete:

```bash
curl -fsS https://<api-host>/health
curl -fsS https://<api-host>/v1/capabilities
```

The frontend intentionally reports `Research API unavailable` when this
variable is missing or the API cannot be reached; it never silently calls a
visitor's localhost from a public build.
