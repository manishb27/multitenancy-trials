# Multi-Tenant SaaS with FastAPI and PostgreSQL

This project demonstrates a **Database-per-Tenant** architecture using FastAPI, SQLAlchemy (Async), and PostgreSQL.

## Architecture

- **Master Database**: Stores tenant information, configurations, and subscriptions.
- **Tenant Databases**: Isolated databases for each tenant (e.g., `tenant_acme`, `tenant_foo`).
- **Tenant Resolution**: Middleware resolves tenant from the `Host` header (subdomain).
- **Dynamic Switching**: Dependency injection switches the database connection based on the resolved tenant.

## Prerequisites

- Python 3.12+
- `uv` package manager
- Docker & Docker Compose (for PostgreSQL)

## Setup

1. **Start Database**:
   ```bash
   docker compose up -d
   ```

2. **Initialize System**:
   ```bash
   uv run init_db.py
   ```

3. **Run Application**:
   ```bash
   uv run uvicorn main:app --reload
   ```

## Usage

### 1. Create a Tenant (Master API)

**POST** `http://localhost:8000/master/tenants/`

```json
{
  "name": "Acme Corp",
  "slug": "acme",
  "enabled_apps": ["inventory"],
  "settings": {}
}
```

*This triggers a background task to create the database `tenant_acme`.*

### 2. Access Tenant API

**POST** `http://acme.localhost:8000/api/v1/products`

*Note: You must use the subdomain `acme.localhost`. If your browser/tool doesn't support `*.localhost`, add `127.0.0.1 acme.localhost` to your `/etc/hosts`.*

**Headers**:
- `Host`: `acme.localhost:8000` (Automatically handled by browsers/curl if using the URL above)

```json
{
  "name": "Super Widget",
  "price": 999
}
```

### 3. Verify Isolation

Try accessing with a different subdomain or invalid tenant.

## Testing

Run the automated test flow:

```bash
uv run test_flow.py
```
