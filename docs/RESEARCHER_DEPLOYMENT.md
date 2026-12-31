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
docker build -f Dockerfile.researcher \
  --build-arg DYNNAV_GIT_COMMIT="$(git rev-parse HEAD)" -t dynnav-researcher-api .
docker run --rm -p 8000:8000 \
  -e DYNNAV_CORS_ORIGINS=https://dyn-nav.vercel.app \
  dynnav-researcher-api
```

The image has no Git checkout, so experiment manifests take the source revision
from `DYNNAV_GIT_COMMIT`, or from `RENDER_GIT_COMMIT`, which Render sets itself.
Without either, the manifest records `unavailable`. In a container `git_dirty` is
always null, because the image cannot show whether its source tree was clean.

The service has no login, and stores experiments on the container's own disk. On
a free plan they are lost at each restart, and anyone with the address can start
experiments. Put it behind authentication before you use it for more than a demo.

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
