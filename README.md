# YouLogiX (YouExpress Logistics API)

REST API for parcel delivery management, role-based access control, public parcel tracking, and customer support built with **FastAPI**, **PostgreSQL**, **SQLAlchemy 2**, **Alembic**, **JWT (Argon2)**, and a containerized **Qwen2.5 1.5B** OpenAI-compatible support chatbot.

## Features

* **Authentication & RBAC**:
  * Short-lived JWT access tokens containing `sub`, `role`, and `exp`.
  * Argon2 password hashing via `pwdlib[argon2]`.
  * Roles (`GESTIONNAIRE`, `LIVREUR`, `CLIENT_EXPEDITEUR`) enforced via `get_current_user` and `require_roles(...)` at the router level plus ownership checks in services (`401` unauthenticated, `403` forbidden).
  * `POST /auth/register` (sender client), `POST /auth/login`, `GET /auth/me`, and manager-only `POST /auth/livreurs`.
* **Public Parcel Tracking**:
  * `GET /public/colis/{colis_id}/statut` without authentication, returning only `statut`, `derniere_mise_a_jour`, and `ville_destination` (zero sensitive data).
* **Zones**: Delivery zone CRUD (`GESTIONNAIRE` only) with unique zone names, postal-code validation (`^\d{5}$`), pagination, sorting, and deletion guard when parcels exist.
* **Clients**: Sender client CRUD (`GESTIONNAIRE` only) with lowercase email normalization, Moroccan phone validation (`0[5-7]\d{8}` or `+212[5-7]\d{8}`), search (`q`), and deletion guard.
* **Recipients**: `Destinataire` CRUD (`GESTIONNAIRE` only) with optional/removable `email` (`PartialUpdateSchema.nullable_fields`) and search by name or phone.
* **Couriers**: `Livreur` CRUD (`GESTIONNAIRE` only) with zone validation, optional zone unassignment, zone filtering, eager loading (`selectinload`), and active-parcel deletion guard (`status != livre`).
* **Parcels & History**:
  * Strict status state machine: `cree -> collect -> en_stock -> en_transit -> livre`.
  * Single-transaction parcel creation and status updates writing `HistoriqueStatut` in the same DB transaction (`flush` in repositories, `commit` in services, `rollback` in `get_db`).
  * Concurrency protection with `SELECT ... FOR UPDATE` (`get_for_update`).
  * Sender clients (`CLIENT_EXPEDITEUR`) can create parcels for themselves and view only their own parcels; couriers (`LIVREUR`) can list and update status on their own assigned parcels; managers (`GESTIONNAIRE`) have full access.
* **Support Chatbot**:
  * `POST /chatbot/ask` (public) backed by `LLMClient` (`httpx`) targeting any OpenAI-compatible `/v1/chat/completions` or Ollama `/api/chat` endpoint.
  * Dynamic `SYSTEM_PROMPT` generated from `StatutColis` and `PrioriteColis` enums.
  * Dedicated error handling (`502 external_service_error`, `503 service_unavailable`, `504 external_service_timeout`) without leaking API keys or upstream traces.
  * Local CPU-ready Docker image published at `hamzalafsioui1/youlogix-llm:latest` (`llm/`).

## Tech Stack

| Layer | Technology |
| :- | :- |
| Web Framework | FastAPI, Pydantic v2, Uvicorn |
| Security | PyJWT, pwdlib (Argon2) |
| Database & ORM | PostgreSQL 17, SQLAlchemy 2, Alembic, psycopg2 |
| HTTP Client | httpx |
| LLM Service | PyTorch (CPU), Hugging Face Transformers (`qwen2.5-1.5b-ecommerce`) |
| Testing | pytest, FastAPI `TestClient`, `httpx.MockTransport` |
| Containers | Docker & Docker Compose |

## Project Structure

```text
youlogix/
├── alembic/                  # Database migrations (70bd0056ea83, a46f9c2d8e13, 0b5f835252ef)
├── app/
│   ├── auth/                 # Utilisateur model, RoleUtilisateur enum, JWT auth, RBAC dependencies
│   ├── chatbot/              # Prompt, schemas, LLMClient, service, router
│   ├── clients/              # Sender client CRUD module
│   ├── colis/                # Parcel rules, filters, CRUD, assignment, status, courier & public routers
│   ├── core/                 # Config, DB session, security, exceptions, logging, pagination, shared types
│   ├── destinataires/        # Recipient CRUD module
│   ├── historique/           # Parcel status history read API & repository
│   ├── livreurs/             # Courier CRUD module
│   ├── scripts/              # Database seed script (app.scripts.seed)
│   ├── zones/                # Delivery zone CRUD module
│   └── main.py               # FastAPI application and router registration
├── docs/
│   └── uml_models.drawio     # Draw.io UML domain class diagram (including Utilisateur & RoleUtilisateur)
├── llm/                      # OpenAI-compatible CPU server & Dockerfile for Qwen2.5-1.5B
├── tests/
│   ├── unit/                 # Isolated unit tests (services, mappers, rules, security)
│   └── integration/          # Endpoint integration tests (PostgreSQL or SQLite fallback)
├── compose.yaml              # PostgreSQL 17, LLM, and FastAPI API services
├── Dockerfile                # Container image for the FastAPI API
├── pytest.ini                # Pytest & coverage configuration (terminal + htmlcov)
├── requirements.txt
└── .env.example
```

## Architecture & UML Diagram

The UML domain model diagram (classes, attributes, keys, `StatutColis`, `PrioriteColis`, and `RoleUtilisateur` enums, aggregations, compositions, and associations) is stored in [`docs/uml_models.drawio`](docs/uml_models.drawio).

## Quick Start with Docker Compose (Recommended)

1. Copy `.env.example` to `.env` and set a strong `JWT_SECRET_KEY`:

```powershell
Copy-Item .env.example .env
```

2. Build and start `postgres`, `llm`, and `api` (the API container automatically runs `alembic upgrade head` on startup):

```powershell
docker compose up -d
```

3. Seed initial zones, couriers, contacts, and test user accounts:

```powershell
docker compose exec api python -m app.scripts.seed
```

4. Access the API:
* Swagger UI: `http://127.0.0.1:8000/docs`
* ReDoc: `http://127.0.0.1:8000/redoc`

## Local Development Setup (Without API Container)

### 1. Environment & Dependencies

```powershell
conda activate youlogix
pip install -r requirements.txt
Copy-Item .env.example .env
```

Main variables in `.env`:

| Variable | Description | Default / Example |
| :- | :- | :- |
| `POSTGRES_DB` | PostgreSQL database name | `youlogix` |
| `POSTGRES_USER` | PostgreSQL user | `youlogix` |
| `POSTGRES_PASSWORD` | PostgreSQL password | `youlogix` |
| `POSTGRES_PORT` | Host port mapped to Postgres `5432` | `5433` |
| `DATABASE_URL` | SQLAlchemy connection string | `postgresql+psycopg2://youlogix:youlogix@localhost:5433/youlogix` |
| `JWT_SECRET_KEY` | Secret key used to sign JWT access tokens | `change-me-use-a-long-random-secret-key` |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime in minutes | `30` |
| `LLM_API_URL` | OpenAI-compatible chat completions URL | `http://localhost:8001/v1/chat/completions` |
| `LLM_API_KEY` | Optional Bearer token for the LLM endpoint | empty |
| `LLM_MODEL` | Model name sent in LLM payloads | `qwen2.5-1.5b-ecommerce` |
| `LLM_TIMEOUT_SECONDS` | HTTP timeout for LLM calls (seconds) | `120` |
| `LLM_MAX_TOKENS` | Max generated tokens per reply | `120` |
| `LLM_TEMPERATURE` | Sampling temperature | `0.2` |
| `LOG_LEVEL` | Application log level | `INFO` |

### 2. Start PostgreSQL & LLM Containers

```powershell
docker compose up -d postgres llm
```

Or run the published Docker Hub LLM image standalone on port `8001`:

```powershell
docker run -d -p 8001:8001 hamzalafsioui1/youlogix-llm:latest
```

### 3. Run Migrations, Seed, and Uvicorn

```powershell
alembic upgrade head
python -m app.scripts.seed
uvicorn app.main:app
```

Seeded development accounts (default password `YouExpress123!` or `SEED_DEFAULT_PASSWORD` env var):
* Manager (`GESTIONNAIRE`): `admin@youexpress.ma`
* Sender client (`CLIENT_EXPEDITEUR`): `client.test@youexpress.ma`
* Courier (`LIVREUR`): `livreur.test@youexpress.ma`

## API Endpoints & Permissions

| Group | Method & Path | Access |
| :- | :- | :- |
| Health | `GET /health` | Public |
| Public Tracking | `GET /public/colis/{colis_id}/statut` | Public |
| Chatbot | `POST /chatbot/ask` | Public |
| Authentication | `POST /auth/register`, `POST /auth/login` | Public |
| Auth Profile | `GET /auth/me` | Authenticated |
| Auth Accounts | `POST /auth/livreurs` | `GESTIONNAIRE` |
| Zones | `POST /zones`, `GET /zones`, `GET /zones/{zone_id}`, `PUT /zones/{zone_id}`, `DELETE /zones/{zone_id}` | `GESTIONNAIRE` |
| Clients | `POST /clients`, `GET /clients`, `GET /clients/{client_id}`, `PUT /clients/{client_id}`, `DELETE /clients/{client_id}` | `GESTIONNAIRE` |
| Destinataires | `POST /destinataires`, `GET /destinataires`, `GET /destinataires/{destinataire_id}`, `PUT /destinataires/{destinataire_id}`, `DELETE /destinataires/{destinataire_id}` | `GESTIONNAIRE` |
| Livreurs | `POST /livreurs`, `GET /livreurs`, `GET /livreurs/{livreur_id}`, `PUT /livreurs/{livreur_id}`, `DELETE /livreurs/{livreur_id}` | `GESTIONNAIRE` |
| Colis Read & Create | `POST /colis`, `GET /colis`, `GET /colis/{colis_id}` | `GESTIONNAIRE`, `CLIENT_EXPEDITEUR` (own only) |
| Colis Admin | `PUT /colis/{colis_id}`, `DELETE /colis/{colis_id}`, `PATCH /colis/{colis_id}/assign`, `PATCH /colis/{colis_id}/statut` | `GESTIONNAIRE` |
| Courier Route | `GET /livreurs/{livreur_id}/colis`, `PATCH /livreurs/{livreur_id}/colis/{colis_id}/statut` | `LIVREUR` (own only), `GESTIONNAIRE` |
| History | `GET /colis/{colis_id}/historique` | `GESTIONNAIRE` |

## Running Tests & Coverage

Run the full unit (`tests/unit/`) and integration (`tests/integration/`) test suite with terminal and HTML (`htmlcov/`) coverage reports (configured in `pytest.ini` with an 80% minimum threshold):

```powershell
pytest
```

The HTML coverage report is generated in `htmlcov/index.html`. To force integration tests against a dedicated PostgreSQL test database (for example, `youlogix_test`), set `TEST_DATABASE_URL`:

```powershell
$env:TEST_DATABASE_URL="postgresql+psycopg2://youlogix:youlogix@localhost:5433/youlogix_test"
pytest
```

Test coverage in `tests/`:
* `tests/unit/test_security.py`: Argon2 password hashing, JWT creation/decoding, expired/tampered/missing-claim rejections.
* `tests/unit/test_colis_rules.py`: Parcel status state-machine unit tests.
* `tests/unit/test_mappers.py`: Unit tests for all schema mappers and pagination pages.
* `tests/unit/test_colis_service.py`: Service-layer unit tests with mocked repositories (parcel creation + history, status transitions, assignment, ownership, update/delete guards).
* `tests/unit/test_services_crud.py`: Service-layer unit tests with mocked repositories for `ZoneService`, `ClientService`, `DestinataireService`, `LivreurService`, `AuthService`, `HistoriqueService`, and `ChatbotService`.
* `tests/integration/test_auth.py`: Registration, login, `/auth/me`, duplicate email (`409`), inactive/invalid login (`401`), and manager-only courier account creation (`403`/`201`/`409`).
* `tests/integration/test_rbac.py`: Unauthenticated `401` checks, public `/chatbot/ask`, `CLIENT_EXPEDITEUR` & `LIVREUR` ownership (`403`), and `GESTIONNAIRE` full access.
* `tests/integration/test_public_colis.py`: Public `GET /public/colis/{id}/statut` without auth, non-sensitive response fields only, history timestamp fallback, and `404`.
* `tests/integration/test_colis_api.py`: End-to-end parcel lifecycle, courier assignment, zone-change unassignment, status transitions, `en_transit` delete guard, history cascade, pagination, filtering, and sorting.
* `tests/integration/test_chatbot.py`: OpenAI & Ollama payload/response parsing, history ordering, `504` timeout, `502` upstream/connection/malformed errors without secret leaks, `503` unconfigured state, and `422` validation.
