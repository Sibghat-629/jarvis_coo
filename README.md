# Jarvis AI COO Skill Registry

## What this project is
This project is a FastAPI backend prototype for a multi-tenant AI COO platform. It focuses on one specific vertical slice: organization-scoped skills and skill-version lifecycle management.

The system is designed to support:
- creating skill drafts
- reviewing skills
- creating immutable skill versions
- activating an approved version
- disabling a skill
- retrieving active skills by department
- storing audit records for version creation and activation
- enforcing organization-level tenant isolation

It is not a full AI COO application and it does not include a frontend or external AI provider integrations.

## What it is about
The goal is to show how a secure multi-tenant backend should behave when multiple organizations share the same system.

Examples:
- ABC Construction has its own skills and versions
- XYZ Builders has its own separate skills and versions
- ABC users cannot access XYZ data
- XYZ users cannot access ABC data

The main security rules are:
- every request is tied to the authenticated user
- the user belongs to one organization
- all data reads and writes are scoped by organization_id
- a skill version cannot be edited after activation
- only an owner can activate or disable a skill
- requested tools are validated and treated as metadata, not permissions

## Project structure
```text
app/
├── api/
├── config.py
├── database.py
├── main.py
├── models/
├── schemas/
├── __init__.py

migrations/

docs/

tests/
README.md
Dockerfile
docker-compose.yml
.env.example
requirements.txt
```

## How to run it locally
### 1) Create the environment
```bash
cd d:\jarvis_Coo
copy .env.example .env
uv venv
.venv\Scripts\Activate.ps1
uv pip install -r requirements.txt
```

### 2) Start the app
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Then open:
- http://localhost:8000/docs for Swagger UI
- http://localhost:8000/health for a basic health check

## How to run with Docker
```bash
docker compose up --build
```

This starts the FastAPI app on port 8000 with a local SQLite database.

## How to check it works
### Swagger test flow
Open the Swagger page at http://localhost:8000/docs and then:
1. Use an authenticated user such as `abc-owner`
2. Create a skill
3. Read the skill
4. Create a version
5. Review the skill
6. Activate the version as the owner
7. Get active skills by department
8. Check audit records
9. Try a member activation and confirm it fails with 403
10. Try a cross-tenant access and confirm it fails with 404 or 403
11. Submit a dangerous requested tool such as `drop_database` and confirm validation rejects it
12. Disable the skill and verify it disappears from runtime results

### API check with curl
```bash
curl http://localhost:8000/health
```

```bash
curl -X POST http://localhost:8000/skills \
  -H "X-User-ID: abc-owner" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Construction Safety Assistant",
    "description": "Helps staff with safety procedures",
    "department": "safety",
    "instructions": "Assist employees with safety-related questions.",
    "requested_tools": ["calendar"]
  }'
```

```bash
curl http://localhost:8000/runtime/skills/safety -H "X-User-ID: abc-owner"
```

### Automated tests
Run:
```bash
pytest
```

This project includes tests for:
- same-organization create/read flows
- cross-tenant access denial
- member activation rejection
- owner activation success
- disabled skill exclusion
- audit logging
- duplicate activation safety
- invalid tool rejection

## Authentication model
This is a prototype, so authentication is intentionally simple. The app expects the `X-User-ID` header and resolves the user from the local database.

Seed users include:
- abc-owner
- abc-member
- xyz-owner
- xyz-member

## Security summary
This backend is designed to demonstrate:
- tenant isolation
- proper ownership checks
- immutable versioning
- role-based activation rules
- audit trail records
- explicit validation of requested tools

## Known limitations
This is a focused evaluation prototype, not a production system.

It does not include:
- a real login system
- production secrets management
- a full frontend
- external LLM integrations
- enterprise-grade RBAC and multi-region deployment

## Final note
If you want to validate the project quickly, the shortest path is:
1. install requirements
2. start the app
3. open Swagger at /docs
4. run pytest

That gives you both a manual API check and an automated verification pass.
