<!--
Sync Impact Report:
- Version change: [unversioned template] -> 1.0.0
- Modified principles: none (initial concrete constitution)
- Added sections: Core Principles; Architecture and Technology Standards;
  Security and Data Standards; Development and Quality Workflow; Governance
- Removed sections: none
- Follow-up TODOs: RATIFICATION_DATE is unknown and requires owner confirmation.
-->
# Developer Interview Platform Constitution

## Core Principles

### I. Separation of Concerns and Public APIs

The React frontend, Django REST Framework backend, and MongoDB data layer MUST remain
separate deployable concerns. Frontend code MUST communicate with backend features only
through documented JSON HTTP APIs. Backend feature logic MUST be organized in Django apps,
shared infrastructure, serializers, repositories, or services rather than embedded in
route definitions. This separation keeps responsibilities explicit and allows independent
testing and deployment.

### II. React and Vite Frontend Standards

The frontend MUST use React with Vite and React Router. Reusable UI MUST live in
`frontend/src/components`, page-level screens MUST live in `frontend/src/pages`, and
cross-cutting authentication state MUST use the existing React context pattern. Tailwind
CSS MUST be the governed styling system for new UI work; until Tailwind tooling is fully
introduced, additions MAY retain the existing `src/styles.css` conventions. Frontend API
base URLs MUST come from `VITE_API_BASE_URL`, secrets MUST NOT be shipped to the browser,
and protected routes MUST use the existing authentication guard.

### III. Django REST Framework and MongoDB Data Standards

The backend MUST use Django REST Framework JSON APIs and MUST NOT introduce Django ORM
database usage. MongoDB access MUST use the PyMongo client in
`backend/infrastructure/mongodb`, and access to a domain collection SHOULD be isolated
behind a repository or service module. Requests MUST be validated by serializers or
equivalent explicit validation, every mutating operation MUST return safe and intentional
data, and MongoDB changes MUST preserve named indexes and collection compatibility.

### IV. Authentication and Authorization

JWT authentication MUST use bearer access tokens signed with `JWT_SECRET_KEY` or the
documented Django secret fallback. Every protected endpoint MUST declare the
authentication and permission classes required for it, and MUST validate the active user
before returning protected data. Passwords MUST be stored using Django password hashing;
plaintext passwords and tokens MUST NOT be logged or persisted as application data.
Frontend tokens SHOULD have the shortest practical lifetime and MUST not be stored in
local secrets or source control.

### V. Testable, Observable, and Reproducible Delivery

Backend changes MUST include focused tests for changed behavior, preferably under
`backend/tests`, and integration changes MUST cover API and MongoDB interactions where
practical. Frontend changes MUST pass the Vite production build, and Docker Compose
changes MUST be validated from a clean `docker compose up --build` startup. Operational
services MUST expose health checks, configuration MUST come from environment variables,
and failures MUST produce actionable JSON API or log output. Planned features MUST remain
clearly separated from deployed Compose services.

## Architecture and Technology Standards

- The full local system MUST run through Docker Compose with three application concerns:
  MongoDB 7, a Django REST Framework backend on port 8000, and a React/Vite frontend on
  port 5173.
- MongoDB MUST remain the persistent data store through PyMongo. The repository MUST use
  the `developer_interview_db` database unless an explicitly reviewed environment override
  is documented. Persistent data MUST use the Compose-managed volume.
- Backend feature boundaries SHOULD follow Django app directories such as
  `apps/accounts`, `apps/syllabus`, and `apps/question_bank`.
- Frontend network calls SHOULD use the shared Axios client and environment-configured base
  URL. Browser state MUST be explicit, and authentication state MUST be restored safely.
- Seed imports and AI question generation MUST remain backend management workflows by
  default. A user-facing API MUST NOT call external AI services as an implicit side effect.
- Python dependencies MUST be declared in `backend/requirements.txt`. Frontend dependencies
  MUST be declared in `frontend/package.json` and locked by `frontend/package-lock.json`.

## Security and Data Standards

- `.env` MUST remain untracked and `.env.example` MUST document every required or optional
  environment variable without real credentials.
- CORS origins, allowed hosts, JWT configuration, MongoDB configuration, and Django debug
  settings MUST come from environment variables and MUST have safe development defaults.
- API responses MUST use DRF status codes consistently and MUST avoid leaking stack traces,
  database internals, password hashes, or unrelated user records.
- MongoDB documents MUST be validated at repository and API boundaries. Email identifiers
  MUST be normalized, unique where required, and checked before writes.
- External service credentials, especially Gemini and JWT secrets, MUST be supplied through
  environment variables and MUST never be committed.

## Development and Quality Workflow

- Implement the smallest complete change that preserves the existing public behavior.
- Feature work MUST be reviewed against the active constitution and its architecture before
  merge. Breaking API, authentication, database schema, or service-boundary changes require
  a migration and compatibility note.
- Run the narrowest relevant tests and builds before delivery. For cross-stack changes, run
  targeted backend tests plus the frontend production build, and verify Docker Compose health
  when service behavior can be affected.
- Database indexes, seed/import commands, and question generation workflows MUST be repeatable
  and MUST be safe to run more than once.
- Generated output, build directories, dependency directories, secrets, and local databases
  MUST NOT be committed unless the project explicitly designates them as source artifacts.

## Governance

This constitution supersedes informal architectural preferences for the repository.
Amendments require a documented change, a semantic-version decision, a sync impact report,
and a migration plan for behavior or compatibility changes. The constitution SHALL be
reviewed whenever the framework, authentication strategy, persistence technology,
container topology, or public API conventions materially change.

- MAJOR changes redefine or remove governing principles or incompatible architecture rules.
- MINOR changes add principles or materially expand architecture, security, or workflow
  requirements.
- PATCH changes clarify wording or correct non-semantic documentation.

Every pull request review MUST verify applicable principles and record any justified exception.
Runtime implementation details that conflict with this document require a constitution
amendment before the implementation is merged.

**Version**: 1.0.0 | **Ratified**: TODO(RATIFICATION_DATE): Confirm project adoption date. | **Last Amended**: 2026-12-08
