# DynNav web architecture

Audited 2026-12-16 from baseline `d30311f9627a68a01fcbfdcab26ecbe8fc26f185`.

The official site and Researcher are separate Next.js static exports. The existing portal build assembles them at the root and /researcher/ respectively, including project base paths. The standalone Vercel application separately provides a synthetic browser A* grid and retained C00–C27 evidence. The Streamlit laboratory has 18 page files; the separate analytics dashboard reads retained legacy CSV summaries. No web frontend is a robot-control service.

Researcher requests go to the FastAPI ASGI entrypoint in apps/api/main.py, importing dynnav/researcher/api.py. The source exposes health, capabilities, system, protocol compilation, validated experiment specifications, execution, cancellation, status, events, results and artifact downloads. Static hosting alone cannot execute this Python service. Existing CORS configuration uses local development origins by default. No authentication or rate limiting was visible in the inspected API; a private deployment, authentication, quotas and artifact isolation must be reviewed before any public compute exposure.

Evidence tiers must remain distinct: synthetic browser computation, synthetic backend experiments, retained recorded-data evidence, simulation and physical execution. Do not equate any tier with physical safety certification. Prefer retaining existing entry points while reducing duplication after API contracts, source registries and deployment mappings are verified. No production routing changes were made.

Researcher client transport (ddc4f9981a3f75449413325d750600e63996ea4f): a public build must explicitly configure NEXT_PUBLIC_DYNNAV_API_URL. Implicit loopback fallback is limited to loopback-hosted pages. Requests time out after 15 seconds, preserve caller abort and server error details, and avoid unnecessary JSON headers for GET. A client timeout does not imply server cancellation. This does not substitute for server-side authentication or resource limits.
