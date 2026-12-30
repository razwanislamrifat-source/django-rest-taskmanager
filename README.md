# Django REST API — Task Manager (DevOps Portfolio)

![CI](https://github.com/razwanislamrifat-source/django-rest-taskmanager/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-blue?style=flat-square&logo=python)
![Django](https://img.shields.io/badge/Django-5.1-green?style=flat-square&logo=django)
![Docker](https://img.shields.io/badge/Docker-Containerized-2496ED?style=flat-square&logo=docker)
![JWT](https://img.shields.io/badge/Auth-JWT-orange?style=flat-square)

A Django REST Framework task manager built as a DevOps portfolio project. The application is secondary; the focus is on the surrounding infrastructure, CI/CD, containerization, and production-grade configuration.

## What this demonstrates

| DevOps practice | Implementation |
|-----------------|----------------|
| Containerization | Multi-stage Dockerfile, non-root user (`django`), minimal `python:3.12-slim` base |
| Orchestration | Docker Compose with PostgreSQL service, health checks, named volume |
| CI/CD | GitHub Actions pipeline: lint → pytest → Trivy container image scan |
| 12-factor config | Environment-driven settings via `python-decouple` + `dj-database-url`; `.env` gitignored |
| Production server | Gunicorn with workers, timeouts, access logging; WhiteNoise for static files |
| Secrets management | No hardcoded secrets; `DJANGO_SECRET_KEY` and `DATABASE_URL` injected via env |
| Rate limiting | DRF throttling (anon 20/hr, user 1000/day, register 20/hr) |
| Security scanning | Trivy scanning built image for CRITICAL vulnerabilities on push to main |
| Dependency pinning | Exact versions in `requirements.txt` |
| Health checks | Container-level (`pg_isready`) + application-level (HTTP `/`) |

## API (brief)

- `POST /api/auth/register/` — create account
- `POST /api/auth/token/` — JWT access/refresh
- `GET|POST /api/tasks/` — list/create tasks (paginated, filtered by status/priority/search)
- `GET|PUT|PATCH|DELETE /api/tasks/{id}/` — task CRUD
- `GET /api/tasks/summary/` — task counts grouped by status and priority

## Local setup

```bash
git clone https://github.com/razwanislamrifat-source/django-rest-taskmanager.git
cd django-rest-taskmanager
cp .env.example .env
python3 -c "import secrets; print(secrets.token_urlsafe(50))"
```

Copy the generated value into the `DJANGO_SECRET_KEY` entry in `.env`, then
start the services:

```bash
docker compose up -d
```

The app refuses to start if `DJANGO_SECRET_KEY` is blank or still has the
example placeholder. `.env` is gitignored; do not commit or share the generated
secret.

API at `http://localhost:8000`.

## Project structure

```
app/              # Django project (taskmanager, tasks, users)
frontend/         # Single-page HTML/JS UI served at root /
Dockerfile        # Multi-stage, non-root build
docker-compose.yml# Postgres + web services
.github/workflows/ci.yml    # GitHub Actions: lint, test, Trivy scan
requirements.txt  # Pinned production dependencies
requirements-dev.txt # Test/lint dependencies
.env.example      # Environment variable template
```

## Known gaps (portfolio roadmap)

These are intentional next steps to evolve this into a full DevOps showcase:

- Kubernetes manifests (Deployment, Service, Ingress, ConfigMap, Secret, HPA, PDB)
- IaC (Terraform/OpenTofu) for infrastructure provisioning
- GitOps (ArgoCD / Flux) for continuous deployment
- Observability stack (Prometheus, Grafana, Loki, Jaeger)
- Secret management at scale (Vault, K8s External Secrets, cloud secret manager)
- Reverse proxy / load balancer (Nginx, Traefik, HAProxy) in front of Gunicorn
- Resource requests & limits, PodDisruptionBudgets
- Dependency scanning (Dependabot / Renovate / Snyk)
- SBOM generation and image signing (Cosign)
- Multi-environment separation (dev / staging / prod)
- Zero-downtime migration strategy and Postgres backup/restore
- Automated rollback, blue-green / canary deployments
- SLI/SLO definitions and runbooks

## License

MIT