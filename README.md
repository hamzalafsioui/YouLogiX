# YouLogiX (YouExpress Logistics API)

REST API for parcel delivery management and customer support built with **FastAPI**, **PostgreSQL**, **SQLAlchemy 2**, **Alembic**, and a containerized **Qwen2.5 1.5B** OpenAI-compatible support chatbot.

## Features

* **Zones**: Delivery zone CRUD with unique zone names, postal-code validation (`^\d{5}$`), pagination, sorting, and deletion guard when parcels exist.
* **Clients**: Sender client CRUD with lowercase email normalization, Moroccan phone validation (`0[5-7]\d{8}` or `+212[5-7]\d{8}`), search (`q`), and deletion guard.
* **Recipients**: `Destinataire` CRUD with optional/removable `email` (`PartialUpdateSchema.nullable_fields`) and search by name or phone.
* **Couriers**: `Livreur` CRUD with zone validation, optional zone unassignment, zone filtering, eager loading (`selectinload`), and active-parcel deletion guard (`status != livre`).
* **Parcels & History**:
  * Strict status state machine: `cree -> collect -> en_stock -> en_transit -> livre`.
  * Single-transaction parcel creation and status updates writing `HistoriqueStatut` in the same DB transaction (`flush` in repositories, `commit` in services, `rollback` in `get_db`).
  * Concurrency protection with `SELECT ... FOR UPDATE` (`get_for_update`).
  * Zone-checked courier assignment (`PATCH /colis/{colis_id}/assign`), manager status updates (`PATCH /colis/{colis_id}/statut`), and courier-scoped routes (`GET /livreurs/{livreur_id}/colis`, `PATCH /livreurs/{livreur_id}/colis/{colis_id}/statut`).
  * Dynamic filtering (`statut`, `priorite`, `zone_id`, `ville`, `livreur_id`, `client_expediteur_id`, `destinataire_id`, `q`) and sorting.
* **Support Chatbot**:
  * `POST /chatbot/ask` backed by `LLMClient` (`httpx`) targeting any OpenAI-compatible `/v1/chat/completions` or Ollama `/api/chat` endpoint.
  * Dynamic `SYSTEM_PROMPT` generated from `StatutColis` and `PrioriteColis` enums.
  * Dedicated error handling (`502 external_service_error`, `503 service_unavailable`, `504 external_service_timeout`) without leaking API keys or upstream traces.
  * Local CPU-ready Docker image published at `hamzalafsioui1/youlogix-llm:latest` (`llm/`).

## Tech Stack

| Layer | Technology |
| :- | :- |
| Web Framework | FastAPI, Pydantic v2, Uvicorn |
| Database & ORM | PostgreSQL 17, SQLAlchemy 2, Alembic, psycopg2 |
| HTTP Client | httpx |
| LLM Service | PyTorch (CPU), Hugging Face Transformers (`qwen2.5-1.5b-ecommerce`) |
| Testing | pytest, FastAPI `TestClient`, `httpx.MockTransport` |
| Containers | Docker & Docker Compose |

## Project Structure

```text
youlogix/
├── alembic/                  # Database migrations (70bd0056ea83, a46f9c2d8e13)
├── app/
│   ├── chatbot/              # Prompt, schemas, LLMClient, service, router
│   ├── clients/              # Sender client CRUD module
│   ├── colis/                # Parcel rules, filters, CRUD, assignment, status, courier router
│   ├── core/                 # Config, DB session, exceptions, logging, pagination, shared types
│   ├── destinataires/        # Recipient CRUD module
│   ├── historique/           # Parcel status history read API & repository
│   ├── livreurs/             # Courier CRUD module
│   ├── scripts/              # Database seed script (app.scripts.seed)
│   ├── zones/                # Delivery zone CRUD module
│   └── main.py               # FastAPI application and router registration
├── docs/
│   └── uml_models.drawio     # Draw.io UML domain class diagram
├── llm/                      # OpenAI-compatible CPU server & Dockerfile for Qwen2.5-1.5B
├── tests/                    # Unit & mocked chatbot tests
├── compose.yaml              # PostgreSQL 17 and LLM services
├── requirements.txt
└── .env.example
```

## Architecture & UML Diagram

The UML domain model diagram (classes, attributes, keys, `StatutColis` / `PrioriteColis` enums, aggregations, compositions, and associations) is stored in [`docs/uml_models.drawio`](docs/uml_models.drawio).

## Installation & Setup

### 1. Environment & Dependencies

Create or activate your Python environment (for example, Conda `youlogix` or a virtual environment) and install dependencies:

```powershell
conda activate youlogix
pip install -r requirements.txt
```

### 2. Configuration (`.env`)

Copy `.env.example` to `.env` and adjust values if needed:

```powershell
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
| `LLM_API_URL` | OpenAI-compatible chat completions URL | `http://localhost:8001/v1/chat/completions` |
| `LLM_API_KEY` | Optional Bearer token for the LLM endpoint | empty |
| `LLM_MODEL` | Model name sent in LLM payloads | `qwen2.5-1.5b-ecommerce` |
| `LLM_TIMEOUT_SECONDS` | HTTP timeout for LLM calls (seconds) | `120` |
| `LLM_MAX_TOKENS` | Max generated tokens per reply | `120` |
| `LLM_TEMPERATURE` | Sampling temperature | `0.2` |
| `LOG_LEVEL` | Application log level | `INFO` |

### 3. Start PostgreSQL & LLM Services

Start PostgreSQL and the containerized LLM server via Docker Compose:

```powershell
docker compose up -d
```

Or run the published Docker Hub LLM image standalone on port `8001`:

```powershell
docker run -d -p 8001:8001 hamzalafsioui1/youlogix-llm:latest
```

Verify the LLM container health:

```powershell
Invoke-RestMethod http://localhost:8001/health
```

### 4. Run Database Migrations & Seed Data

Apply all Alembic migrations:

```powershell
alembic upgrade head
```

Seed initial zones, couriers, and sample sender/recipient contacts:

```powershell
python -m app.scripts.seed
```

### 5. Run the API Server

```powershell
uvicorn app.main:app
```

Interactive API docs are available at:
* Swagger UI: `http://127.0.0.1:8000/docs`
* ReDoc: `http://127.0.0.1:8000/redoc`

## API Endpoints Summary

| Group | Method & Path | Description |
| :- | :- | :- |
| Health | `GET /health` | Service health check |
| Zones | `POST /zones`, `GET /zones`, `GET /zones/{zone_id}`, `PUT /zones/{zone_id}`, `DELETE /zones/{zone_id}` | Zone management |
| Clients | `POST /clients`, `GET /clients`, `GET /clients/{client_id}`, `PUT /clients/{client_id}`, `DELETE /clients/{client_id}` | Sender client management |
| Destinataires | `POST /destinataires`, `GET /destinataires`, `GET /destinataires/{destinataire_id}`, `PUT /destinataires/{destinataire_id}`, `DELETE /destinataires/{destinataire_id}` | Recipient management |
| Livreurs | `POST /livreurs`, `GET /livreurs`, `GET /livreurs/{livreur_id}`, `PUT /livreurs/{livreur_id}`, `DELETE /livreurs/{livreur_id}` | Courier management |
| Colis | `POST /colis`, `GET /colis`, `GET /colis/{colis_id}`, `PUT /colis/{colis_id}`, `DELETE /colis/{colis_id}` | Parcel CRUD & search |
| Colis Workflow | `PATCH /colis/{colis_id}/assign`, `PATCH /colis/{colis_id}/statut` | Assign courier & update status |
| Courier Route | `GET /livreurs/{livreur_id}/colis`, `PATCH /livreurs/{livreur_id}/colis/{colis_id}/statut` | Courier-scoped parcel list & updates |
| History | `GET /colis/{colis_id}/historique` | Paginated parcel status history |
| Chatbot | `POST /chatbot/ask` | Customer support Q&A |

## Running Tests

Run the automated unit and mocked chatbot test suite:

```powershell
pytest -q
```

Test coverage in `tests/`:
* `tests/test_colis_rules.py`: Lifecycle transitions, self-transitions, skipping steps, backward transitions, and final `livre` state.
* `tests/test_chatbot.py`: OpenAI & Ollama payload/response parsing, history ordering, `504` timeout, `502` upstream/connection/malformed errors without secret leaks, `503` unconfigured state, and `422` input validation.

## Chatbot Example Request

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8000/chatbot/ask" -ContentType "application/json" -Body '{"question": "What does the en_stock status mean?"}'
```
