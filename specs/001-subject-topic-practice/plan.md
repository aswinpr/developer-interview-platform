# Implementation Plan: Subject and Topic Practice Selection

**Branch**: `001-subject-topic-practice` | **Date**: 2026-12-09 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-subject-topic-practice/spec.md`

## Summary

Add subject-wide and selected-topic scopes to the existing practice workflow. The existing `/api/questions/options/` and `/api/questions/` DRF endpoints will remain the API surface: options will expose eligible subject/topic counts under the current role, difficulty, and category; question listing will validate and enforce subject/scope/topic filters while keeping `status: "published"`. The React `Practice` page will consume those options through the existing Axios client and present subject, scope, topics, live count, and empty-state recovery without removing existing filters.

## Technical Context

**Language/Version**: Python (Django project; deployed in backend container), JavaScript/JSX (React + Vite).
**Primary Dependencies**: Django REST Framework, PyMongo, React, React Router, Axios, Tailwind CSS project convention/current shared styles.
**Storage**: MongoDB `developer_interview_db`; `questions` and `syllabus` collections via `backend/infrastructure/mongodb/client.py`.
**Testing**: Existing backend tests under `backend/tests`; frontend package scripts in `frontend/package.json`. Planned validation is endpoint-focused plus frontend production build.
**Target Platform**: Docker Compose web application (Django API :8000, Vite frontend :5173, MongoDB 7).
**Project Type**: Full-stack web application.
**Performance Goals**: Return exact live counts with the options response; avoid extra client round-trips per topic and retain bounded question retrieval.
**Constraints**: Public read-only endpoints currently use `AllowAny`; do not introduce ORM use, new persistence, or broaden scope on insufficient inventory. `roles` is an array; stored subject is `subject_group`; stored category is `interview_category`; topic values in current seed data are leaf labels, not necessarily syllabus paths. Difficulty/category seed values include aliases/casing that existing endpoints expose as stored.
**Scale/Scope**: One practice setup page and the existing question-bank/syllabus APIs; no persistent practice-selection entity.

## Constitution Check

*Gate: evaluated before research and again after design.*

- Separation of concerns/public APIs: PASS — keep DRF JSON endpoints, question-bank/syllabus view boundaries, and React API calls.
- React/Vite conventions: PASS — update page-level `frontend/src/pages/Practice.jsx`, retain shared Axios client and current styling conventions.
- Django/PyMongo data standards: PASS — query through configured PyMongo `db`; validate new query parameters explicitly; no ORM or schema migration.
- Authentication/security: PASS — read endpoints remain public as current question/syllabus endpoints are; return published questions only and do not expose answer fields in listing.
- Testable delivery: PASS — include focused backend API/query coverage and frontend build validation in implementation tasks; no Compose/schema changes anticipated.

## Project Structure

### Documentation (this feature)

```text
specs/001-subject-topic-practice/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
└── contracts/
    └── practice-selection.md
```

### Source Code (repository root)

```text
backend/
├── apps/
│   ├── question_bank/
│   │   ├── views.py                 # options counts and constrained question listing
│   │   └── urls.py                  # existing options/list routes
│   └── syllabus/
│       ├── views.py                 # syllabus taxonomy/role endpoints
│       └── urls.py
├── infrastructure/mongodb/client.py
└── tests/                           # focused question options/list API tests
frontend/
└── src/
    ├── api/client.js                # shared Axios API client
    └── pages/Practice.jsx           # practice selection and session setup
```

**Structure Decision**: Continue within the existing two-project web application. The current question-bank view owns availability and question retrieval; syllabus view provides canonical taxonomy. No new service/deployable is justified. If topic identity cannot be joined safely from the existing leaf-label data, implement a compatibility mapping in the question-bank service boundary rather than changing persisted question schema as part of this feature.

## Complexity Tracking

No constitution violations identified.
