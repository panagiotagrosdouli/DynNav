# Streamlit configuration

This directory contains the shared Streamlit runtime configuration for the DynNav
research dashboard.

## Current configuration

- Dark research-laboratory theme with DynNav blue/cyan accents.
- Headless server mode for hosted deployments and CI smoke tests.
- 50 MB upload limit for supported map/evidence inputs.
- Usage statistics disabled.

The application entry point is:

```text
app/dashboard.py
```

The complete page map is documented in [`../app/README.md`](../app/README.md).
The dashboard package is installed with:

```bash
python -m pip install -e ".[dashboard,dev]"
streamlit run app/dashboard.py
```

## Validation

The Streamlit workflow checks:

- page structure and contribution renderer registration;
- dashboard and evidence-page runtime behavior;
- headless startup and health endpoint;
- contribution renderer shards;
- recorded-data and publication-evidence contracts.

This configuration does not enable ROS 2, Nav2, Gazebo, hardware access, secrets,
or physical-robot validation. Those capabilities require separate workflows and
evidence artifacts.

---

## Navigation

- [DynNav project root](../README.md)
