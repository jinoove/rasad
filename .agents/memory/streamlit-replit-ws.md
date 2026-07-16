---
name: Streamlit-Replit WebSocket incompatibility
description: Why Streamlit fails to render in Replit preview and what to use instead.
---

Streamlit requires a persistent WebSocket session for all content delivery. Replit's external proxy uses HTTP/2, which does not forward WebSocket upgrades the way Streamlit expects. Result: the app starts, static files serve fine (200 OK), but the browser JS never receives any data — the page shows a permanent loading skeleton.

**Why:** Replit's mTLS proxy layer doesn't forward Streamlit's WebSocket protocol correctly over HTTP/2. React/Vite apps are unaffected because their main content is delivered via HTTP; WebSocket (HMR) is optional.

**How to apply:** For data dashboards in Replit, use FastAPI + Plotly JSON served as HTTP endpoints, with a Plotly.js frontend doing AJAX calls. This works perfectly through Replit's HTTP/2 proxy.

**Also:** Artifact routing — if the artifact.toml has multiple services, paths like `/api` are routed to their designated port. Don't use `/api/` prefix for endpoints in a service that isn't the designated API service, or requests will 502. Keep one service routing everything (`paths = ["/"]`) when there's no separate API server.
