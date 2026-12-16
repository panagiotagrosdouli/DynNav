# Deployment matrix

| Surface | Known source | Provider status |
|---|---|---|
| Official site / Researcher | website + apps/web | Combined static export workflow exists; Pages disabled according to GitHub repository metadata |
| Standalone Vercel | vercel_app | Configuration exists; no corresponding project visible in authorized Vercel team |
| Repository homepage | https://dyn-nav.vercel.app | Vercel scoped deployment lookup returned 404; actual website HTTP status unknown |
| Streamlit lab | app/dashboard.py | Hosted URL unverified |
| Analytics | analysis/dashboard.py | Hosted URL unverified |
| FastAPI | apps/api/main.py | Hosted URL unverified; public compute exposure not approved |

No preview deployment, production promotion, DNS, Pages activation or billing changes were made. Set DYNNAV_SITE_URL only to a verified public site origin/base path; canonical metadata must be route-specific. Next.js static exports do not run the FastAPI backend. Existing Pages workflow deploys only on explicit dispatch with deploy_pages=true; do not enable Pages without authorization. Confirm provider project linkage, root, build, Node version, environment variable names and access before preview deployment.

## Provider update — 2026-12-16

Vercel's automatic PR #518 deployment for dyn-nav was reported failed due to the daily free deployment quota (more than 100; api-deployments-free-per-day). Evidence: https://github.com/panagiotagrosdouli/DynNav/pull/518#issuecomment-7764768672. This establishes a quota blocker for that attempt only, not a build failure, project root mapping or current public HTTP status. No manual deployment, quota bypass or paid upgrade was attempted.
