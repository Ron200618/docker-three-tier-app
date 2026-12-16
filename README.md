# Docker Three-Tier Application

[![Docker CI](https://github.com/Ron200618/docker-three-tier-app/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/Ron200618/docker-three-tier-app/actions/workflows/ci.yml)

## Project Overview

A small three-tier application demonstrating containerized web delivery, an API backend, and a PostgreSQL database orchestrated with Docker Compose. Nginx serves the static page and proxies `/users` requests to a Flask API; the API reads user records from PostgreSQL. The Compose configuration publishes the web service on the local host at `127.0.0.1:8082`.

This repository is a learning and portfolio project, not a claim of production readiness or complete security.

## Architecture

```mermaid
graph LR
    Client[Browser or API client] -->|HTTP :8082| Web[Nginx webserver]
    Web -->|Static content| HTML[Mounted html/ files]
    Web -->|/users proxy :5000| API[Flask API with Gunicorn]
    API -->|PostgreSQL :5432| DB[(PostgreSQL database)]
    DB -->|Persistent data| Volume[(postgres_data volume)]

    Web --- FrontendNet[frontend-network]
    API --- FrontendNet
    API --- BackendNet[backend-network]
    DB --- BackendNet
```

## Technology Stack

- **Container orchestration:** Docker Compose
- **Web tier:** Nginx (`nginx:alpine`) serving static HTML and proxying the API
- **Application tier:** Python 3.12, Flask 3.1.3, and Gunicorn 27.0.1
- **Data tier:** PostgreSQL 17 Alpine; `psycopg2-binary` 2.9.13 connects the backend
- **CI and image scanning:** GitHub Actions, Docker Compose, and Trivy 0.77.0

## Project Structure

```text
.
├── .github/workflows/ci.yml  # CI workflow: validate, build, scan, and test
├── .env.example              # Example database settings
├── Dockerfile                # Standalone Nginx image definition
├── backend/
│   ├── Dockerfile            # Multi-stage Python backend image
│   ├── app.py                # Flask routes and PostgreSQL access
│   └── requirements.txt      # Pinned Python dependencies
├── compose.yaml              # Services, networks, health checks, and volumes
├── database/init.sql         # Initial users table and sample record
├── html/index.html           # Static landing page
└── nginx/default.conf        # Static file and API proxy routes
```

## Docker Compose Configuration

`compose.yaml` defines three services:

| Service | Role | Exposure and storage |
| --- | --- | --- |
| `webserver` | Serves `html/` and proxies `/users` to the backend | Publishes container port 80 on host `127.0.0.1:8082`; HTML and Nginx configuration are bind-mounted read-only |
| `backend` | Flask API served by Gunicorn | Built from `backend/`; receives database connection settings through environment variables |
| `database` | PostgreSQL data store | Uses the named `postgres_data` volume and mounts `database/init.sql` read-only for initialization |

The database name, user, and password are read from `.env`. The example file contains a placeholder password; replace it with a suitable local value before starting the stack. The named volume preserves database data across ordinary container restarts.

## Network Segmentation

Compose creates two bridge networks. `webserver` and `backend` share `frontend-network`, allowing Nginx to reach the API. `backend` and `database` share `backend-network`, allowing the API to connect to PostgreSQL. The database is not published on a host port, while the backend is reachable from Nginx over the Compose network. The web port is bound to loopback rather than all host interfaces.

## Container Security

The backend image uses a multi-stage build and runs the application as the unprivileged `appuser`. Compose also drops all Linux capabilities from the backend container and enables `no-new-privileges`. Static content, the Nginx configuration, and the database initialization script are mounted read-only.

These are scoped hardening measures, not a complete security assessment. The example uses environment variables for database credentials and does not provide a secrets-management system or TLS configuration.

## Vulnerability Remediation

The backend image's reported Trivy result improved from **11 fixable HIGH findings to zero findings** under the configured severity and fixability filters. The CI scan uses `--scanners vuln`, `--severity HIGH,CRITICAL`, and `--ignore-unfixed`, and exits with an error when a matching finding is reported.

The workflow scans the built backend image; this result does not represent every image or component in the stack and does not mean the project is vulnerability-free. Findings can change as base images and vulnerability databases evolve.

## Health Checks and Service Dependencies

Compose health checks run every 10 seconds, allow 5 seconds per check, retry three times, and use a 10-second start period. PostgreSQL is checked with `pg_isready`; the backend and webserver checks request their `/users` endpoint. Startup dependencies are health-based: the backend waits for a healthy database, and Nginx waits for a healthy backend.

## GitHub Actions CI Pipeline

The **Docker CI** workflow runs for pushes and pull requests targeting `main`. It:

1. Checks out the repository and creates `.env` from `.env.example`.
2. Validates the Compose configuration and builds the backend image.
3. Scans that image with Trivy using the filters described above.
4. Starts the Compose application and waits for health checks.
5. Calls `http://localhost:8082/users` and verifies that the response includes the sample user `Steve`.
6. Runs `docker compose down -v` even after a failure to clean up the CI environment.

## Getting Started

Prerequisites: Docker Engine with the Docker Compose plugin, and Git.

```bash
git clone https://github.com/Ron200618/docker-three-tier-app.git
cd docker-three-tier-app
cp .env.example .env
```

Edit `.env` and replace the example password, then build and start the services:

```bash
docker compose up --build -d --wait --wait-timeout 120
```

Open [http://localhost:8082/](http://localhost:8082/) for the static page, or query the API:

```bash
curl --fail http://localhost:8082/users
```

Stop the services while retaining database data with `docker compose down`. To also delete the database volume and its data, use `docker compose down -v`.

## Screenshots

No screenshots are currently committed in the repository. The landing page is available at `http://localhost:8082/` after starting the stack.

## Lessons Learned

- Compose health checks and `depends_on` health conditions make service startup order explicit; merely starting a container does not establish that its dependency is ready.
- Separate frontend and backend bridge networks limit which services need to share a network, while the API connects the two tiers that require communication.
- Running the backend with reduced privileges and read-only mounts provides practical hardening without treating those controls as a substitute for broader security work.
- A CI pipeline that validates configuration, scans the built image, and exercises an API response gives repeatable feedback on both container build and service integration.
- Vulnerability remediation results need their scan scope and filters alongside the count so that a clean filtered result is not mistaken for proof of zero risk.
